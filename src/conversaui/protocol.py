from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any


class EventType(str, Enum):
    RUN_STARTED = "run_started"
    TEXT_DELTA = "text_delta"
    AUDIO_MESSAGE = "audio_message"
    FILE_MESSAGE = "file_message"
    FORM_MESSAGE = "form_message"
    RUN_FINISHED = "run_finished"
    RUN_ERROR = "run_error"


@dataclass(frozen=True, slots=True)
class Message:
    role: str
    content: str


@dataclass(frozen=True, slots=True)
class Event:
    type: EventType
    run_id: str
    data: dict[str, Any]
    protocol_version: str = "1.0"

    def to_sse(self) -> str:
        payload = asdict(self)
        payload["type"] = self.type.value
        return f"event: {self.type.value}\ndata: {json.dumps(payload)}\n\n"

