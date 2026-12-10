"""FastAPI entrypoint for the LibraVoice backend."""

from limits import run_audio_pair, run_voice, allow_chat
import asyncio
import base64
from collections import deque
import secrets
import json
import os
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import Request, Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from sqlalchemy.orm import Session

from fastapi.responses import JSONResponse
from summaries import summary_worker
from settings import validate_config, retention_loop
from management import router as management_router
from auth import require_admin, router as auth_router, valid_session
from routes_reservations import admin_res_router, student_res_router
from call_service import (
    VALID_CALL_STATUSES,
    get_analytics_calls_by_date_in_db,
    get_analytics_overview_in_db,
    get_analytics_status_in_db,
    get_analytics_usage_in_db,
    get_call_detail_in_db,
    get_call_transcript_in_db,
    list_calls_in_db,
)
from database import check_database_health, get_db, init_db
from exotel import handle_exotel_websocket
from gemini import (
    LIVE_INPUT_SAMPLE_RATE,
    LIVE_OUTPUT_SAMPLE_RATE,
    GeminiConfigurationError,
    GeminiRateLimitError,
    GeminiServiceError,
    get_gemini_service,
)
from library_service import (
    get_book_availability_in_db,
    get_book_details_in_db,
    get_book_location_in_db,
    get_branches_summary_in_db,
    get_library_info_in_db,
    list_books_in_db,
    search_books_in_db,
)
from models import (
    AnalyticsCallsByDateResponse,
    AnalyticsOverviewResponse,
    AnalyticsStatusResponse,
    AnalyticsUsageResponse,
    BookAvailabilityResponse,
    BookDetailResponse,
    BookLocationResponse,
    BookSummary,
    BranchSummary,
    CallListResponse,
    CallSessionSummary,
    CallTranscriptResponse,
    ChatRequest,
    ChatResponse,
    DatabaseStatus,
    GeminiStatus,
    HealthResponse,
    LibraryInfoItem,
    WebSocketEvent,
)

load_dotenv()


def _parse_cors_origins() -> list[str]:
    """Parse comma-separated CORS origins from the environment."""
    raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return origins or ["http://localhost:5173"]


class TranscriptConnectionManager:
    """Manages active WebSocket clients subscribed to live call transcripts."""

    def __init__(self) -> None:
        self._queues: dict[WebSocket, asyncio.Queue] = {}
        self._recent: deque[dict] = deque(maxlen=250)
        self._active: dict[str, dict] = {}
        self._sequence = 0

    async def serve(self, websocket: WebSocket) -> None:
        await websocket.accept()
        queue = asyncio.Queue(maxsize=256)
        self._queues[websocket] = queue
        queue.put_nowait({"type": "sync", "events": list(self._recent), "active": list(self._active.values())})

        async def send():
            while True:
                if not valid_session(websocket.cookies.get("lv_admin")):
                    await websocket.close(code=1008)
                    return
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=10)
                except TimeoutError:
                    continue
                if item is None:
                    await websocket.close(code=1013)
                    return
                await asyncio.wait_for(websocket.send_json(item), timeout=5)

        async def receive():
            while True:
                message = await websocket.receive_text()
                if "ping" in message.lower() and not queue.full():
                    queue.put_nowait({"type":"pong"})

        try:
            await run_audio_pair(send, receive)
        except (WebSocketDisconnect, TimeoutError, RuntimeError):
            pass
        finally:
            self._queues.pop(websocket, None)

    async def broadcast(self, event: WebSocketEvent) -> None:
        self._sequence += 1
        event.sequence = self._sequence
        payload = event.model_dump(mode="json")
        self._recent.append(payload)
        if event.call_id and event.type == "call.started":
            self._active[event.call_id] = payload
        elif event.call_id and event.type in {"call.ended","call.failed"}:
            self._active.pop(event.call_id, None)
        for queue in self._queues.values():
            if queue.full():
                # Signal a reconnect and let the client resync with bounded history.
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(None)
            else:
                queue.put_nowait(payload)


transcript_manager = TranscriptConnectionManager()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize backend resources on application startup."""
    validate_config(_parse_cors_origins())
    init_db()
    retention = asyncio.create_task(retention_loop()) if os.getenv("APP_ENV") == "production" else None
    worker = asyncio.create_task(summary_worker()) if get_gemini_service().is_configured else None
    try:
        yield
    finally:
        if worker:
            worker.cancel()
            with suppress(asyncio.CancelledError):
                await worker
        if retention:
            retention.cancel()
            with suppress(asyncio.CancelledError):
                await retention


app = FastAPI(
    title=os.getenv("APP_NAME", "LibraVoice"),
    description="Backend foundation for LibraVoice – AI-Powered Voice Library Assistant",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(management_router)
app.include_router(student_res_router)
app.include_router(admin_res_router)


@app.middleware("http")
async def verify_write_origin(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"} and request.url.path.startswith(
        ("/api/auth", "/api/admin", "/api/student")
    ):
        if request.headers.get("origin") not in _parse_cors_origins():
            return JSONResponse({"detail": "Unrecognized origin."}, status_code=403)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    """Return backend server, database, and Gemini configuration status."""
    db_healthy, db_dialect = check_database_health()
    gemini_status = get_gemini_service().get_status()

    return HealthResponse(
        status="ok" if db_healthy else "degraded",
        service=os.getenv("APP_NAME", "LibraVoice"),
        environment=os.getenv("APP_ENV", "development"),
        timestamp=datetime.now(timezone.utc),
        database=DatabaseStatus(connected=db_healthy, dialect=db_dialect),
        gemini=GeminiStatus(
            configured=bool(gemini_status["configured"]),
            model=str(gemini_status["model"]),
        ),
    )


@app.post("/api/chat", response_model=ChatResponse, tags=["AI Librarian"])
async def chat_with_librarian(payload: ChatRequest) -> ChatResponse:
    """Send a text question to the Gemini-powered AI librarian."""
    if not allow_chat():
        raise HTTPException(429, "Chat request limit reached. Try again in one minute.")
    gemini_service = get_gemini_service()
    context_text: str | None = None
    if payload.history:
        turns = [
            f"{str(item.get('role', 'user')).upper()}: {str(item.get('text', '')).strip()}"
            for item in payload.history[-8:]
            if isinstance(item, dict) and str(item.get("text", "")).strip()
        ]
        if turns:
            context_text = "Recent conversation:\n" + "\n".join(turns)
    try:
        reply = await gemini_service.ask_librarian(payload.message, context=context_text)
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except GeminiRateLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    except GeminiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    return ChatResponse(
        response=reply,
        model=gemini_service.model,
        timestamp=datetime.now(timezone.utc),
    )


@app.get("/api/books", response_model=list[BookSummary], tags=["Library"])
def list_books(
    branch: str | None = Query(default=None, description="Optional branch filter"),
    availability: str | None = Query(
        default=None,
        description="Optional filter: 'available' or 'unavailable'",
    ),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List all books in the library catalog with copy availability summaries."""
    return list_books_in_db(db, branch=branch, availability=availability)


@app.get("/api/books/search", response_model=list[BookSummary], tags=["Library"])
def search_books_endpoint(
    q: str = Query(..., description="Search query for title, author, branch, or category"),
    branch: str | None = Query(default=None, description="Optional branch filter"),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Search books by title, author, branch, or category."""
    if not q.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query 'q' must not be empty.",
        )
    return search_books_in_db(db, query=q, branch=branch)


@app.get("/api/books/{book_id}", response_model=BookDetailResponse, tags=["Library"])
def get_book_detail(book_id: int, db: Session = Depends(get_db)) -> dict:
    """Get full details and copy records for a specific book."""
    book = get_book_details_in_db(db, book_id=book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} was not found.",
        )
    return book


@app.get(
    "/api/books/{book_id}/availability",
    response_model=BookAvailabilityResponse,
    tags=["Library"],
)
def get_book_availability_endpoint(
    book_id: int, db: Session = Depends(get_db)
) -> dict:
    """Return total, available, issued, and reserved copy counts for a book."""
    availability = get_book_availability_in_db(db, book_id=book_id)
    if availability is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} was not found.",
        )
    return availability


@app.get(
    "/api/books/{book_id}/location",
    response_model=BookLocationResponse,
    tags=["Library"],
)
def get_book_location_endpoint(book_id: int, db: Session = Depends(get_db)) -> dict:
    """Return physical shelf and rack locations of available copies."""
    location = get_book_location_in_db(db, book_id=book_id)
    if location is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} was not found.",
        )
    return location


@app.get("/api/library/info", response_model=list[LibraryInfoItem], tags=["Library"])
def get_library_info_endpoint(
    information_type: str | None = Query(default=None, description="Optional info type"),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return general college library information, rules, hours, and contacts."""
    return get_library_info_in_db(db, information_type=information_type)


@app.get("/api/branches", response_model=list[BranchSummary], tags=["Library"])
def get_branches_endpoint(db: Session = Depends(get_db)) -> list[dict]:
    """Return all academic branches and their book/copy distribution."""
    return get_branches_summary_in_db(db)


@app.get("/api/calls", response_model=CallListResponse, dependencies=[Depends(require_admin)], tags=["Calls & Analytics"])
def list_calls_endpoint(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=10, ge=1, le=100, description="Items per page"),
    status_filter: str | None = Query(
        default=None,
        alias="status",
        description="Optional status filter: COMPLETED, FAILED, DISCONNECTED, IN_PROGRESS",
    ),
    q: str | None = Query(
        default=None,
        description="Optional search by call ID, masked caller number, or disconnect reason",
    ),
    db: Session = Depends(get_db),
) -> dict:
    """List recent phone call sessions with pagination and filtering."""
    if status_filter and status_filter.strip().upper() not in VALID_CALL_STATUSES | {"ALL"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status filter '{status_filter}'.",
        )
    return list_calls_in_db(
        db,
        page=page,
        page_size=page_size,
        status=status_filter,
        search=q,
    )


@app.get("/api/calls/{call_id}", response_model=CallSessionSummary, dependencies=[Depends(require_admin)], tags=["Calls & Analytics"])
def get_call_detail_endpoint(call_id: str, db: Session = Depends(get_db)) -> dict:
    """Return details for a single call session."""
    call = get_call_detail_in_db(db, call_id=call_id)
    if call is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call session '{call_id}' was not found.",
        )
    return call


@app.get(
    "/api/calls/{call_id}/transcript",
    response_model=CallTranscriptResponse,
    dependencies=[Depends(require_admin)], tags=["Calls & Analytics"],
)
def get_call_transcript_endpoint(call_id: str, db: Session = Depends(get_db)) -> dict:
    """Return full chronological conversation transcript for a call session."""
    result = get_call_transcript_in_db(db, call_id=call_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call session '{call_id}' was not found.",
        )
    return result


@app.get(
    "/api/analytics/overview",
    response_model=AnalyticsOverviewResponse,
    dependencies=[Depends(require_admin)], tags=["Calls & Analytics"],
)
def get_analytics_overview_endpoint(db: Session = Depends(get_db)) -> dict:
    """Return overview KPI statistics for the call analytics dashboard."""
    return get_analytics_overview_in_db(db)


@app.get(
    "/api/analytics/calls",
    response_model=AnalyticsCallsByDateResponse,
    dependencies=[Depends(require_admin)], tags=["Calls & Analytics"],
)
def get_analytics_calls_endpoint(
    days: int = Query(default=7, ge=1, le=90, description="Number of days to aggregate"),
    db: Session = Depends(get_db),
) -> dict:
    """Return daily call counts grouped by date."""
    return get_analytics_calls_by_date_in_db(db, days=days)


@app.get(
    "/api/analytics/status",
    response_model=AnalyticsStatusResponse,
    dependencies=[Depends(require_admin)], tags=["Calls & Analytics"],
)
def get_analytics_status_endpoint(db: Session = Depends(get_db)) -> dict:
    """Return call outcome status distribution."""
    return get_analytics_status_in_db(db)


@app.get(
    "/api/analytics/usage",
    response_model=AnalyticsUsageResponse,
    dependencies=[Depends(require_admin)], tags=["Calls & Analytics"],
)
def get_analytics_usage_endpoint(db: Session = Depends(get_db)) -> dict:
    """Return call duration and conversation message volume statistics."""
    return get_analytics_usage_in_db(db)


@app.websocket("/ws/transcripts")
async def live_transcripts_socket(websocket: WebSocket) -> None:
    """WebSocket channel prepared for future live call transcript streaming."""
    if websocket.headers.get("origin") not in _parse_cors_origins() or not valid_session(websocket.cookies.get("lv_admin")):
        await websocket.close(code=1008)
        return
    await transcript_manager.serve(websocket)


@app.websocket("/ws/voice")
async def voice_assistant_socket(websocket: WebSocket) -> None:
    """Bidirectional WebSocket bridge between browser mic/speaker and Gemini Live API."""
    if websocket.headers.get("origin") not in _parse_cors_origins():
        await websocket.close(code=1008)
        return
    await run_voice(websocket, browser_voice_session)


async def browser_voice_session(websocket: WebSocket) -> None:
    await websocket.accept()
    gemini_service = get_gemini_service()

    if not gemini_service.is_configured:
        await websocket.send_json(
            {
                "type": "error",
                "message": "Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env.",
            }
        )
        await websocket.close(code=1008)
        return

    can_send_audio = asyncio.Event()
    can_send_audio.set()

    try:
        async with gemini_service.connect_live_session() as session:
            await websocket.send_json(
                {
                    "type": "session_started",
                    "model": gemini_service.live_model,
                    "input_sample_rate": LIVE_INPUT_SAMPLE_RATE,
                    "output_sample_rate": LIVE_OUTPUT_SAMPLE_RATE,
                }
            )

            greeting = "Welcome to LibraVoice. What library book can I help you find?"
            if os.getenv("APP_ENV") == "provisioning":
                greeting += " I use the published catalogue snapshot. Current availability can change."
            await session.send_realtime_input(text="Greet the visitor aloud once using this wording: " + greeting)

            async def forward_browser_to_gemini() -> None:
                while True:
                    message = await websocket.receive()
                    if message.get("type") == "websocket.disconnect":
                        break

                    raw_bytes = message.get("bytes")
                    if raw_bytes:
                        await can_send_audio.wait()
                        await session.send_realtime_input(
                            audio=genai_types.Blob(
                                data=raw_bytes,
                                mime_type=f"audio/pcm;rate={LIVE_INPUT_SAMPLE_RATE}",
                            )
                        )
                        continue

                    raw_text = message.get("text")
                    if raw_text:
                        try:
                            parsed = json.loads(raw_text)
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(parsed, dict):
                            continue
                        msg_type = parsed.get("type")
                        if msg_type == "ping":
                            await websocket.send_json({"type": "pong"})
                        elif msg_type == "text" and isinstance(parsed.get("text"), str):
                            text_prompt = parsed["text"].strip()
                            if text_prompt:
                                await can_send_audio.wait()
                                await session.send_client_content(
                                    turns=genai_types.Content(
                                        role="user",
                                        parts=[genai_types.Part(text=text_prompt)],
                                    ),
                                    turn_complete=True,
                                )

            async def forward_gemini_to_browser() -> None:
                while True:
                    async for response in session.receive():
                        if response.tool_call and response.tool_call.function_calls:
                            can_send_audio.clear()
                            try:
                                fn_responses: list[genai_types.FunctionResponse] = []
                                tool_names: list[str] = []
                                for fc in response.tool_call.function_calls:
                                    tool_name = fc.name or ""
                                    tool_names.append(tool_name)
                                    tool_result = await asyncio.to_thread(
                                        gemini_service.execute_live_tool_call,
                                        tool_name,
                                        dict(fc.args or {}),
                                    )
                                    fn_responses.append(
                                        genai_types.FunctionResponse(
                                            id=fc.id,
                                            name=tool_name,
                                            response={"result": tool_result},
                                        )
                                    )
                                await websocket.send_json(
                                    {"type": "tool_call", "tools": tool_names}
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
                            await websocket.send_json({"type": "interrupted"})
                            continue

                        if (
                            server_content.input_transcription
                            and server_content.input_transcription.text
                        ):
                            text_val = server_content.input_transcription.text
                            await websocket.send_json(
                                {
                                    "type": "transcript",
                                    "speaker": "user",
                                    "text": text_val,
                                }
                            )
                            await transcript_manager.broadcast(
                                WebSocketEvent(
                                    type="transcript",
                                    message=f"Student: {text_val}",
                                )
                            )

                        if (
                            server_content.output_transcription
                            and server_content.output_transcription.text
                        ):
                            text_val = server_content.output_transcription.text
                            await websocket.send_json(
                                {
                                    "type": "transcript",
                                    "speaker": "librarian",
                                    "text": text_val,
                                }
                            )
                            await transcript_manager.broadcast(
                                WebSocketEvent(
                                    type="transcript",
                                    message=f"LibraVoice: {text_val}",
                                )
                            )

                        if server_content.model_turn and server_content.model_turn.parts:
                            for part in server_content.model_turn.parts:
                                if part.inline_data and part.inline_data.data:
                                    await websocket.send_bytes(part.inline_data.data)

                        if server_content.turn_complete:
                            await websocket.send_json({"type": "turn_complete"})

            await run_audio_pair(forward_browser_to_gemini, forward_gemini_to_browser)

    except WebSocketDisconnect:
        return
    except genai_errors.APIError as exc:
        err_msg = (
            "The AI librarian is currently rate-limited. Please try again shortly."
            if exc.code == 429
            else "Gemini Live session failed due to an API error. Please check your configuration."
        )
        with suppress(Exception):
            await websocket.send_json({"type": "error", "message": err_msg})
            await websocket.close(code=1011)
    except Exception:
        with suppress(Exception):
            await websocket.send_json(
                {
                    "type": "error",
                    "message": "Voice session disconnected unexpectedly. Please try again.",
                }
            )
            await websocket.close(code=1011)


@app.websocket("/ws/exotel")
async def exotel_voice_socket(websocket: WebSocket) -> None:
    """WebSocket adapter endpoint for Exotel Voicebot Applet (AgentStream)."""
    username = os.getenv("EXOTEL_WS_USER", "")
    password = os.getenv("EXOTEL_WS_PASSWORD", "")
    expected = b"Basic " + base64.b64encode(f"{username}:{password}".encode())
    provided = websocket.headers.get("authorization", "").encode()
    if not username or not password or not secrets.compare_digest(expected, provided):
        await websocket.close(code=1008)
        return
    await run_voice(websocket, lambda ws: handle_exotel_websocket(ws, transcript_broadcaster=transcript_manager))
