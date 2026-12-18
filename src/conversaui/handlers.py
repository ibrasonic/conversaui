from __future__ import annotations

import inspect
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from typing import Any, Protocol, TypeAlias

from starlette.concurrency import iterate_in_threadpool, run_in_threadpool

from conversaui.config import VoiceNote
from conversaui.forms import ChatForm
from conversaui.media import ChatFile
from conversaui.protocol import Message

ResponsePart: TypeAlias = str | VoiceNote | ChatFile | ChatForm


class ChatHandler(Protocol):
    def __call__(self, message: str, history: Sequence[Message]) -> Any: ...


async def iterate_response(
    handler: ChatHandler,
    message: str,
    history: Sequence[Message],
) -> AsyncIterator[ResponsePart]:
    async for part in iterate_handler(handler, message, history):
        yield part


async def iterate_handler(
    handler: Callable[..., Any],
    *args: object,
) -> AsyncIterator[ResponsePart]:
    if inspect.iscoroutinefunction(handler) or inspect.isasyncgenfunction(handler):
        result = handler(*args)
    else:
        result = await run_in_threadpool(handler, *args)
    async for part in iterate_result(result):
        yield part


async def iterate_result(result: Any) -> AsyncIterator[ResponsePart]:
    if inspect.isawaitable(result):
        result = await result

    if isinstance(result, (str, VoiceNote, ChatFile, ChatForm)):
        yield result
        return

    if isinstance(result, AsyncIterator):
        async for chunk in result:
            yield _response_part(chunk)
        return

    if isinstance(result, Iterator):
        async for chunk in iterate_in_threadpool(result):
            yield _response_part(chunk)
        return

    raise TypeError(
        "Chat handlers must return text, a VoiceNote, a ChatFile, a ChatForm, an "
        "iterator of response parts, or an awaitable of one of those values."
    )


def _response_part(value: object) -> ResponsePart:
    if not isinstance(value, (str, VoiceNote, ChatFile, ChatForm)):
        raise TypeError(
            "Streaming chunks must be text, VoiceNote, ChatFile, or ChatForm objects, "
            f"received {type(value).__name__}."
        )
    return value

