"""Bound provider activity for the single-worker voice bridge."""
import asyncio
import os
import time
from collections import deque

active: set[asyncio.Task] = set()
chat_starts: deque[float] = deque()


def positive_setting(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value < 1:
        raise ValueError(f"{name} must be positive.")
    return value


def allow_chat() -> bool:
    now = time.monotonic()
    while chat_starts and chat_starts[0] <= now - 60:
        chat_starts.popleft()
    if len(chat_starts) >= positive_setting("CHAT_REQUESTS_PER_MINUTE", 20):
        return False
    chat_starts.append(now)
    return True


async def run_voice(websocket, handler):
    if len(active) >= positive_setting("MAX_CONCURRENT_CALLS", 4):
        await websocket.close(code=1013)
        return
    task = asyncio.current_task()
    active.add(task)
    try:
        async with asyncio.timeout(positive_setting("MAX_CALL_SECONDS", 600)):
            await handler(websocket)
    except TimeoutError:
        await websocket.close(code=1000, reason="Session duration limit reached")
    finally:
        active.discard(task)


async def run_audio_pair(upstream, downstream):
    tasks = [asyncio.create_task(upstream()), asyncio.create_task(downstream())]
    try:
        finished, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in finished:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
