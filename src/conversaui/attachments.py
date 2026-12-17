from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from conversaui.protocol import Message

DEFAULT_ATTACHMENT_MIME_TYPES = (
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "video/mp4",
    "video/webm",
    "application/pdf",
    "text/plain",
)


@dataclass(frozen=True, slots=True)
class AttachmentUpload:
    content: bytes
    content_type: str
    filename: str

    @property
    def size(self) -> int:
        return len(self.content)


class AttachmentHandler(Protocol):
    def __call__(
        self,
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> Any: ...


@dataclass(frozen=True, slots=True)
class AttachmentInput:
    handler: AttachmentHandler | None = None
    endpoint: str | None = None
    max_files: int = 3
    max_file_size: int = 10 * 1024 * 1024
    max_total_size: int = 20 * 1024 * 1024
    mime_types: tuple[str, ...] = DEFAULT_ATTACHMENT_MIME_TYPES

    def __post_init__(self) -> None:
        if self.handler is None and self.endpoint is None:
            raise ValueError("AttachmentInput requires a backend `handler` or `endpoint`.")
        if self.handler is not None and self.endpoint is not None:
            raise ValueError(
                "AttachmentInput accepts either `handler` or `endpoint`, not both."
            )
        if self.max_files <= 0:
            raise ValueError("AttachmentInput max_files must be greater than zero.")
        if self.max_file_size <= 0:
            raise ValueError("AttachmentInput max_file_size must be greater than zero.")
        if self.max_total_size < self.max_file_size:
            raise ValueError(
                "AttachmentInput max_total_size must be at least max_file_size."
            )
        normalized_types = tuple(
            content_type.strip().lower() for content_type in self.mime_types
        )
        if not normalized_types or any(not item for item in normalized_types):
            raise ValueError("AttachmentInput requires at least one supported MIME type.")
        if len(normalized_types) != len(set(normalized_types)):
            raise ValueError("AttachmentInput MIME types must be unique.")
        unsupported = set(normalized_types) - set(DEFAULT_ATTACHMENT_MIME_TYPES)
        if unsupported:
            supported = ", ".join(DEFAULT_ATTACHMENT_MIME_TYPES)
            raise ValueError(
                "AttachmentInput only supports content-validated MIME types. "
                f"Supported types: {supported}."
            )
        object.__setattr__(self, "mime_types", normalized_types)

    @property
    def browser_endpoint(self) -> str:
        return self.endpoint or "/api/attachments"


def sanitize_attachment_filename(filename: str | None) -> str:
    leaf = (filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    sanitized = "".join(character for character in leaf if character.isprintable())
    sanitized = sanitized.strip().strip(".")
    return sanitized[:255] or "attachment"


def validate_attachment_content(content: bytes, content_type: str) -> bool:
    if content_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if content_type == "image/gif":
        return content.startswith((b"GIF87a", b"GIF89a"))
    if content_type == "image/webp":
        return (
            len(content) >= 12
            and content.startswith(b"RIFF")
            and content[8:12] == b"WEBP"
        )
    if content_type == "video/mp4":
        return len(content) >= 12 and content[4:8] == b"ftyp"
    if content_type == "video/webm":
        return content.startswith(b"\x1a\x45\xdf\xa3")
    if content_type == "application/pdf":
        return b"%PDF-" in content[:1024]
    if content_type == "text/plain":
        if b"\x00" in content:
            return False
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            return False
        return True
    return False
