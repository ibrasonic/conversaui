from collections.abc import AsyncIterator, Sequence
from threading import get_ident

import pytest

from conversaui import VoiceNote
from conversaui.handlers import ResponsePart, iterate_response
from conversaui.protocol import Message


async def collect(handler: object) -> list[ResponsePart]:
    chunks: list[ResponsePart] = []
    async for chunk in iterate_response(handler, "Hello", []):  # type: ignore[arg-type]
        chunks.append(chunk)
    return chunks


@pytest.mark.asyncio
async def test_sync_string_handler() -> None:
    event_loop_thread = get_ident()

    def handler(message: str, history: Sequence[Message]) -> str:
        assert get_ident() != event_loop_thread
        return f"{message} {len(history)}"

    assert await collect(handler) == ["Hello 0"]


@pytest.mark.asyncio
async def test_async_streaming_handler() -> None:
    async def handler(
        message: str,
        history: Sequence[Message],
    ) -> AsyncIterator[str]:
        del message, history
        yield "Hello"
        yield " world"

    assert await collect(handler) == ["Hello", " world"]


@pytest.mark.asyncio
async def test_sync_generator_iteration_runs_off_event_loop() -> None:
    event_loop_thread = get_ident()
    iteration_threads: list[int] = []

    def handler(message: str, history: Sequence[Message]):
        del message, history
        iteration_threads.append(get_ident())
        yield "Hello"
        iteration_threads.append(get_ident())
        yield " world"

    assert await collect(handler) == ["Hello", " world"]
    assert iteration_threads
    assert all(thread != event_loop_thread for thread in iteration_threads)


@pytest.mark.asyncio
async def test_invalid_handler_result_is_explicit() -> None:
    def handler(message: str, history: Sequence[Message]) -> int:
        del message, history
        return 42

    with pytest.raises(TypeError, match="must return text"):
        await collect(handler)


@pytest.mark.asyncio
async def test_voice_note_handler_result() -> None:
    note = VoiceNote(b"audio", content_type="audio/mpeg", transcript="Hello")

    def handler(message: str, history: Sequence[Message]) -> VoiceNote:
        del message, history
        return note

    assert await collect(handler) == [note]

