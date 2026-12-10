"""Exotel Voicebot Applet (AgentStream) WebSocket adapter for LibraVoice.

Translates between Exotel's JSON + base64 PCM protocol and the Google Gemini
Live API without modifying the browser `/ws/voice` protocol.
"""

from limits import run_audio_pair
import asyncio
import json
import logging
from time import monotonic
from contextlib import AsyncExitStack
from agent_settings import session_preferences
from insights import save_report, tool_observation
import re
import uuid
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from audio_utils import (
    PcmChunkBuffer,
    decode_base64_audio,
    encode_base64_audio,
    StreamResampler,
)
from call_service import (
    append_transcript_message,
    finalize_call_session,
    start_call_session,
)
from database import SessionLocal
from gemini import (
    LIVE_INPUT_SAMPLE_RATE,
    LIVE_OUTPUT_SAMPLE_RATE,
    get_gemini_service,
)

logger = logging.getLogger("libravoice.exotel")

DEFAULT_EXOTEL_SAMPLE_RATE = 8000
SUPPORTED_EXOTEL_SAMPLE_RATES = {8000, 16000, 24000}


@dataclass
class ExotelCallState:
    """Tracks active Exotel stream metadata and outbound audio buffering."""

    stream_sid: str = ""
    call_sid: str = ""
    caller_number: str | None = None
    session_started_in_db: bool = False
    sample_rate: int = DEFAULT_EXOTEL_SAMPLE_RATE
    greeted: bool = False
    final_status: str = "DISCONNECTED"
    disconnect_reason: str | None = None
    active_speaker: str | None = None
    transcript_parts: list[str] = field(default_factory=list)
    outbound_buffer: PcmChunkBuffer = field(default_factory=PcmChunkBuffer)


def _db_start_session(
    call_id: str, stream_sid: str | None, caller_number: str | None
) -> None:
    """Synchronous DB helper executed in a worker thread."""
    with SessionLocal() as db:
        start_call_session(
            db,
            call_id=call_id,
            stream_sid=stream_sid,
            caller_number=caller_number,
        )


def _db_append_transcript(call_id: str, speaker: str, text: str) -> None:
    """Synchronous DB helper executed in a worker thread."""
    with SessionLocal() as db:
        append_transcript_message(db, call_id=call_id, speaker=speaker, text=text)


def _db_finalize_session(
    call_id: str, status: str, disconnect_reason: str | None
) -> None:
    """Synchronous DB helper executed in a worker thread."""
    with SessionLocal() as db:
        finalize_call_session(
            db,
            call_id=call_id,
            status=status,
            disconnect_reason=disconnect_reason,
        )


def parse_sample_rate(raw_value: Any, fallback: int = DEFAULT_EXOTEL_SAMPLE_RATE) -> int:
    """Parse a negotiated Exotel sample rate, validating positive integer values."""
    if raw_value is None:
        return fallback
    try:
        parsed = int(str(raw_value).strip())
    except (TypeError, ValueError):
        return fallback
    if parsed not in SUPPORTED_EXOTEL_SAMPLE_RATES:
        return fallback
    return parsed


async def _send_exotel_media(
    websocket: WebSocket,
    stream_sid: str,
    pcm_chunk: bytes,
) -> None:
    """Send a single Exotel-formatted outbound media JSON frame."""
    await websocket.send_json(
        {
            "event": "media",
            "stream_sid": stream_sid,
            "media": {
                "payload": encode_base64_audio(pcm_chunk),
            },
        }
    )


async def _send_exotel_clear(websocket: WebSocket, stream_sid: str) -> None:
    """Send an Exotel clear event to flush queued audio on caller barge-in."""
    await websocket.send_json(
        {
            "event": "clear",
            "stream_sid": stream_sid,
        }
    )


async def handle_exotel_websocket(
    websocket: WebSocket,
    transcript_broadcaster: Any | None = None,
) -> None:
    """Handle an Exotel Voicebot Applet WebSocket connection end-to-end."""
    accepted_at = monotonic()
    await websocket.accept()
    gemini_service = get_gemini_service()

    if not gemini_service.is_configured:
        logger.error("Exotel call rejected: GEMINI_API_KEY is not configured.")
        await websocket.close(code=1008)
        return

    query_rate = websocket.query_params.get("sample-rate")
    state = ExotelCallState(
        sample_rate=parse_sample_rate(query_rate, DEFAULT_EXOTEL_SAMPLE_RATE)
    )
    inbound = StreamResampler(state.sample_rate, LIVE_INPUT_SAMPLE_RATE)
    outbound = StreamResampler(LIVE_OUTPUT_SAMPLE_RATE, state.sample_rate)
    can_send_audio = asyncio.Event()
    can_send_audio.set()
    stop_event = asyncio.Event()
    observations = []
    first_audio_ms = None
    farewell_has_audio = False
    utterance_id = None
    speaking = False
    first_audio = True
    idle_since = None
    reminder_sent = False
    closing = False
    playback_until = 0.0

    async def ensure_db_session() -> None:
        if state.session_started_in_db:
            return
        if not state.call_sid:
            state.call_sid = f"EXO-{state.stream_sid or uuid.uuid4().hex[:10]}"
        state.session_started_in_db = True
        with suppress(Exception):
            await asyncio.to_thread(
                _db_start_session,
                state.call_sid,
                state.stream_sid or None,
                state.caller_number,
            )

    async def flush_active_transcript() -> None:
        if not state.active_speaker or not state.transcript_parts:
            state.active_speaker = None
            state.transcript_parts.clear()
            return
        speaker = state.active_speaker
        text = "".join(state.transcript_parts).strip()
        text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email redacted]", text)
        text = re.sub(r"(?<!\w)\+?\d[\d ().-]{6,}\d(?!\w)", "[number redacted]", text)
        state.active_speaker = None
        state.transcript_parts.clear()
        if not text:
            return
        await ensure_db_session()
        with suppress(Exception):
            await asyncio.to_thread(_db_append_transcript, state.call_sid, speaker, text)

        await publish("transcript.final", text, speaker)

    async def record_transcript_chunk(speaker: str, chunk: str) -> None:
        if not chunk:
            return
        if state.active_speaker and state.active_speaker != speaker:
            await flush_active_transcript()
        nonlocal utterance_id
        if not state.active_speaker:
            utterance_id = uuid.uuid4().hex
        state.active_speaker = speaker
        state.transcript_parts.append(chunk)
        # Withhold the unfinished token, including email fragments, until a boundary.
        complete = re.sub(r"\S+$", "", "".join(state.transcript_parts)).strip()
        if complete:
            safe = re.sub(r"\S*@\S*|\S*\d\S*", "[redacted]", complete)
            await publish("transcript.partial", safe, speaker)

    async def publish(kind: str, text: str, speaker: str | None = None, elapsed_ms: int | None = None) -> None:
        if transcript_broadcaster is None:
            return
        from models import WebSocketEvent

        with suppress(Exception):
            await transcript_broadcaster.broadcast(
                WebSocketEvent(type=kind, call_id=state.call_sid, message=text, speaker=speaker, elapsed_ms=elapsed_ms, utterance_id=utterance_id if speaker else None)
            )

    try:
        prefs = await asyncio.to_thread(session_preferences)
        async with AsyncExitStack() as stack:
            started = monotonic()
            async with asyncio.timeout(12):
                session = await stack.enter_async_context(gemini_service.connect_live_session(telephone=True))
            connect_ms = round((monotonic()-started)*1000)

            async def send_audio(chunk):
                nonlocal first_audio, speaking, playback_until, first_audio_ms, farewell_has_audio
                await _send_exotel_media(websocket, state.stream_sid, chunk)
                now = monotonic()
                playback_until = max(playback_until, now) + len(chunk)/(2*state.sample_rate)
                if closing:
                    farewell_has_audio = True
                if first_audio:
                    first_audio_ms = round((now-accepted_at)*1000)
                    await publish("audio.first_sent", "First outbound audio sent to Exotel.", elapsed_ms=round((now-accepted_at)*1000))
                    first_audio = False
                if not speaking:
                    speaking = True
                    await publish("agent.speaking", "Streaming response audio.")

            async def monitor_idle():
                nonlocal idle_since, reminder_sent, closing
                while True:
                    await asyncio.sleep(.5)
                    if idle_since is None or speaking or not can_send_audio.is_set():
                        continue
                    elapsed = monotonic() - max(idle_since, playback_until)
                    limit = prefs.farewell_seconds if reminder_sent else prefs.silence_seconds
                    if elapsed < limit:
                        continue
                    idle_since = None
                    closing = reminder_sent
                    reminder_sent = True
                    prompt = "Politely say goodbye now." if closing else "Briefly ask whether the caller still needs help."
                    await session.send_realtime_input(text=prompt)



            async def forward_exotel_to_gemini() -> None:
                nonlocal idle_since, reminder_sent, closing, inbound, outbound
                while not stop_event.is_set():
                    message = await websocket.receive()
                    if message.get("type") == "websocket.disconnect":
                        if state.final_status != "COMPLETED":
                            state.final_status = "DISCONNECTED"
                            state.disconnect_reason = (
                                "Caller or Exotel closed the WebSocket unexpectedly."
                            )
                        stop_event.set()
                        break

                    raw_text = message.get("text")
                    if not raw_text:
                        continue

                    try:
                        payload = json.loads(raw_text)
                    except json.JSONDecodeError:
                        logger.warning("Ignoring malformed JSON frame from Exotel.")
                        continue

                    if not isinstance(payload, dict):
                        continue

                    event = payload.get("event")

                    if event == "connected":
                        logger.info("Exotel WebSocket connected event received.")

                    elif event == "start":
                        start_data = payload.get("start")
                        if not isinstance(start_data, dict):
                            start_data = {}

                        state.stream_sid = str(
                            payload.get("stream_sid")
                            or start_data.get("stream_sid")
                            or state.stream_sid
                        )
                        state.call_sid = str(
                            start_data.get("call_sid") or state.call_sid
                        )
                        raw_from = start_data.get("from")
                        if isinstance(raw_from, str) and raw_from.strip():
                            digits = "".join(char for char in raw_from if char.isdecimal())
                            state.caller_number = "***" + digits[-2:] if digits else None

                        media_fmt = start_data.get("media_format")
                        if isinstance(media_fmt, dict):
                            negotiated_rate = parse_sample_rate(
                                media_fmt.get("sample_rate"),
                                state.sample_rate,
                            )
                            if negotiated_rate != state.sample_rate:
                                state.sample_rate = negotiated_rate
                                inbound = StreamResampler(negotiated_rate, LIVE_INPUT_SAMPLE_RATE)
                                outbound = StreamResampler(LIVE_OUTPUT_SAMPLE_RATE, negotiated_rate)

                        await ensure_db_session()
                        if not state.greeted:
                            state.greeted = True
                            await publish("call.started", "Telephone connection established.")
                            await publish("call.connected", "Gemini Live connected.", elapsed_ms=connect_ms)
                            await session.send_realtime_input(text=(
                                f"Open with this welcome wording: {prefs.greeting!r}. "
                                "Always disclose that this call is transcribed. "
                                f"Response style: {prefs.response_style}."
                            ))

                        logger.info(
                            "Exotel stream started (stream_sid=%s, call_sid=%s, sample_rate=%d)",
                            state.stream_sid,
                            state.call_sid,
                            state.sample_rate,
                        )

                    elif event == "media":
                        media_obj = payload.get("media")
                        if not isinstance(media_obj, dict):
                            continue
                        b64_payload = media_obj.get("payload")
                        if not isinstance(b64_payload, str):
                            continue

                        raw_pcm = decode_base64_audio(b64_payload)
                        if not raw_pcm or len(raw_pcm)>100*1024:
                            continue

                        pcm_16k = await asyncio.to_thread(inbound.convert, raw_pcm)
                        if not pcm_16k:
                            continue

                        await session.send_realtime_input(
                            audio=genai_types.Blob(
                                data=pcm_16k,
                                mime_type=f"audio/pcm;rate={LIVE_INPUT_SAMPLE_RATE}",
                            )
                        )

                    elif event == "dtmf":
                        dtmf_obj = payload.get("dtmf")
                        if isinstance(dtmf_obj, dict):
                            logger.info("Exotel DTMF event received.")

                    elif event == "stop":
                        logger.info(
                            "Exotel stream stopped (stream_sid=%s).", state.stream_sid
                        )
                        state.final_status = "COMPLETED"
                        state.disconnect_reason = None
                        stop_event.set()
                        break

            async def forward_gemini_to_exotel() -> None:
                nonlocal speaking, idle_since, reminder_sent, closing, playback_until, outbound, farewell_has_audio
                while not stop_event.is_set():
                    async for response in session.receive():
                        if stop_event.is_set():
                            break

                        if response.tool_call and response.tool_call.function_calls:
                            can_send_audio.clear()
                            try:
                                fn_responses: list[genai_types.FunctionResponse] = []
                                for fc in response.tool_call.function_calls:
                                    tool_name = fc.name or ""
                                    idle_since = None
                                    await publish("tool.started", tool_name)
                                    tool_start = monotonic()
                                    if tool_name == "finish_call":
                                        closing = True
                                        tool_result = {"accepted":True,"next":"Say a short farewell before disconnecting."}
                                    else:
                                        tool_result = await asyncio.to_thread(
                                            gemini_service.execute_live_tool_call, tool_name, dict(fc.args or {}))
                                    latency = round((monotonic()-tool_start)*1000)
                                    observation = tool_observation(tool_name, tool_result, latency)
                                    observations.append(observation)
                                    await publish("tool.failed" if "error" in tool_result else "tool.completed", tool_name, elapsed_ms=latency)
                                    fn_responses.append(
                                        genai_types.FunctionResponse(
                                            id=fc.id,
                                            name=tool_name,
                                            response={"result": tool_result},
                                        )
                                    )
                                await session.send_tool_response(
                                    function_responses=fn_responses
                                )
                            finally:
                                can_send_audio.set()

                        server_content = response.server_content
                        if not server_content:
                            continue

                        if server_content.interrupted:
                            state.outbound_buffer.clear()
                            outbound = StreamResampler(LIVE_OUTPUT_SAMPLE_RATE, state.sample_rate)
                            await flush_active_transcript()
                            if state.stream_sid:
                                await _send_exotel_clear(websocket, state.stream_sid)
                            speaking = closing = reminder_sent = farewell_has_audio = False
                            playback_until = 0.0
                            idle_since = monotonic()
                            await publish("agent.interrupted", "Cleared queued audio.")

                        if (
                            server_content.input_transcription
                            and server_content.input_transcription.text
                        ):
                            idle_since = None
                            reminder_sent = closing = False
                            tx = server_content.input_transcription.text
                            await record_transcript_chunk("CALLER", tx)

                        if (
                            server_content.output_transcription
                            and server_content.output_transcription.text
                        ):
                            tx = server_content.output_transcription.text
                            await record_transcript_chunk("LIBRAVOICE", tx)

                        if not server_content.interrupted and server_content.model_turn and server_content.model_turn.parts:
                            for part in server_content.model_turn.parts:
                                if part.inline_data and part.inline_data.data:
                                    pcm_out = await asyncio.to_thread(outbound.convert, part.inline_data.data)
                                    for chunk in state.outbound_buffer.push(pcm_out):
                                        await send_audio(chunk)

                        if server_content.turn_complete:
                            await flush_active_transcript()
                            trailing = state.outbound_buffer.flush()
                            if trailing:
                                await send_audio(trailing)
                            speaking = False
                            idle_since = monotonic()
                            if closing and farewell_has_audio:
                                await asyncio.sleep(max(0, playback_until-monotonic()))
                                state.final_status = "COMPLETED"
                                await websocket.close(code=1000)
                                return
                            await publish("agent.listening", "Ready for the caller.")

            watchdog = asyncio.create_task(monitor_idle())
            try:
                await run_audio_pair(forward_exotel_to_gemini, forward_gemini_to_exotel)
            finally:
                watchdog.cancel()
                await asyncio.gather(watchdog, return_exceptions=True)

    except WebSocketDisconnect:
        if state.final_status != "COMPLETED":
            state.final_status = "DISCONNECTED"
            state.disconnect_reason = "Caller or Exotel closed the WebSocket unexpectedly."
        logger.info("Exotel WebSocket disconnected (stream_sid=%s).", state.stream_sid)
    except genai_errors.APIError as exc:
        state.final_status = "FAILED"
        if exc.code == 429:
            state.disconnect_reason = "Gemini Live API rate limit (429)."
            logger.warning("Gemini Live rate-limited during Exotel call (429).")
        else:
            state.disconnect_reason = f"Gemini Live API error (code={exc.code})."
            logger.error("Gemini Live APIError during Exotel call: code=%s", exc.code)
        with suppress(Exception):
            await websocket.close(code=1011)
    except Exception:
        state.final_status = "FAILED"
        state.disconnect_reason = "Unexpected error in Exotel voice session."
        logger.exception("Unexpected error in Exotel WebSocket handler.")
        with suppress(Exception):
            await websocket.close(code=1011)
    finally:
        await flush_active_transcript()
        if state.session_started_in_db and state.call_sid:
            await publish("call.failed" if state.final_status == "FAILED" else "call.ended", state.final_status)
            with suppress(Exception):
                await asyncio.to_thread(
                    _db_finalize_session,
                    state.call_sid,
                    state.final_status,
                    state.disconnect_reason,
                )

            with suppress(Exception):
                await asyncio.to_thread(save_report, state.call_sid, state.final_status, observations, first_audio_ms)
