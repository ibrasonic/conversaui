from __future__ import annotations

import mimetypes
from dataclasses import dataclass
from pathlib import Path

from conversaui.attachments import (
    sanitize_attachment_filename,
    validate_attachment_content,
)

PREVIEWABLE_MIME_TYPES = {
    "image/gif",
    "image/jpeg",
    "image/png",
    "image/webp",
    "video/mp4",
    "video/webm",
}


@dataclass(frozen=True, slots=True)
class ChatFile:
    """A temporary file displayed in an assistant message."""

    source: bytes | Path
    filename: str
    content_type: str
    label: str | None = None

    def __init__(
        self,
        source: bytes | str | Path,
        *,
        filename: str | None = None,
        content_type: str | None = None,
        label: str | None = None,
    ) -> None:
        normalized_source = Path(source).resolve() if isinstance(source, (str, Path)) else source
        if isinstance(normalized_source, bytes):
            if not normalized_source:
                raise ValueError("ChatFile content cannot be empty.")
            if filename is None:
                raise ValueError("ChatFile filename is required for byte content.")
        elif not normalized_source.is_file():
            raise FileNotFoundError(f"ChatFile source does not exist: {normalized_source}")

        resolved_filename = sanitize_attachment_filename(
            filename
            or (
                normalized_source.name
                if isinstance(normalized_source, Path)
                else "download"
            )
        )
        resolved_content_type = (
            content_type
            or mimetypes.guess_type(resolved_filename)[0]
            or "application/octet-stream"
        ).split(";", 1)[0].strip().lower()
        if "/" not in resolved_content_type:
            raise ValueError("ChatFile content_type must be a valid MIME type.")
        if label is not None and not label.strip():
            raise ValueError("ChatFile label cannot be empty.")
        if resolved_content_type in PREVIEWABLE_MIME_TYPES:
            if isinstance(normalized_source, bytes):
                header = normalized_source[:1024]
            else:
                with normalized_source.open("rb") as file:
                    header = file.read(1024)
            if not validate_attachment_content(header, resolved_content_type):
                raise ValueError(
                    "ChatFile preview content does not match its declared MIME type."
                )

        object.__setattr__(self, "source", normalized_source)
        object.__setattr__(self, "filename", resolved_filename)
        object.__setattr__(self, "content_type", resolved_content_type)
        object.__setattr__(self, "label", label.strip() if label else None)

    @property
    def size(self) -> int:
        if isinstance(self.source, bytes):
            return len(self.source)
        return self.source.stat().st_size

    @property
    def previewable(self) -> bool:
        return self.content_type in PREVIEWABLE_MIME_TYPES
