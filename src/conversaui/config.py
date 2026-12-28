from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlparse

from conversaui.protocol import Message


@dataclass(frozen=True, slots=True)
class AudioUpload:
    content: bytes
    content_type: str
    filename: str


@dataclass(frozen=True, slots=True)
class VoiceNote:
    source: bytes | str | Path
    content_type: str | None = None
    transcript: str | None = None
    input_transcript: str | None = None
    label: str = "Voice note"

    def __post_init__(self) -> None:
        if isinstance(self.source, bytes) and not self.source:
            raise ValueError("VoiceNote audio content cannot be empty.")
        if isinstance(self.source, bytes) and self.content_type is None:
            raise ValueError("VoiceNote content_type is required for audio bytes.")
        if isinstance(self.source, str):
            scheme = urlparse(self.source).scheme
            if scheme and scheme not in {"http", "https"} and not Path(self.source).drive:
                raise ValueError("VoiceNote URLs must use HTTP or HTTPS.")
        if self.content_type and not self.content_type.startswith("audio/"):
            raise ValueError("VoiceNote content_type must be an audio MIME type.")
        if self.transcript is not None and not self.transcript.strip():
            raise ValueError("VoiceNote transcript cannot be empty.")
        if self.input_transcript is not None and not self.input_transcript.strip():
            raise ValueError("VoiceNote input_transcript cannot be empty.")
        if not self.label.strip():
            raise ValueError("VoiceNote label cannot be empty.")


class VoiceHandler(Protocol):
    def __call__(self, upload: AudioUpload, history: Sequence[Message]) -> Any: ...


@dataclass(frozen=True, slots=True)
class Conversation:
    id: str
    title: str
    messages: tuple[Message, ...]

    def __init__(
        self,
        id: str,
        title: str,
        messages: Sequence[Message],
    ) -> None:
        if not id.strip():
            raise ValueError("Conversation id cannot be empty.")
        if not title.strip():
            raise ValueError("Conversation title cannot be empty.")
        if any(message.role not in {"user", "assistant"} for message in messages):
            raise ValueError("Conversation messages require role `user` or `assistant`.")
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "messages", tuple(messages))


class ConversationLoader(Protocol):
    def __call__(self) -> Any: ...


@dataclass(frozen=True, slots=True)
class ConversationHistory:
    loader: ConversationLoader


@dataclass(frozen=True, slots=True)
class Sound:
    path: Path
    volume: float = 1.0

    def __init__(self, path: str | Path, *, volume: float = 1.0) -> None:
        if not 0 <= volume <= 1:
            raise ValueError("Sound volume must be between 0 and 1.")
        object.__setattr__(self, "path", Path(path).resolve())
        object.__setattr__(self, "volume", volume)


SoundValue = str | Path | Sound | None


@dataclass(frozen=True, slots=True)
class Sounds:
    sent: SoundValue = None
    received: SoundValue = None
    error: SoundValue = None
    recording_start: SoundValue = None
    recording_stop: SoundValue = None

    def resolved(self) -> dict[str, Sound]:
        sounds: dict[str, Sound] = {}
        for item in fields(self):
            value = getattr(self, item.name)
            if value is not None:
                sounds[item.name] = value if isinstance(value, Sound) else Sound(value)
        return sounds


@dataclass(frozen=True, slots=True)
class VoiceInput:
    handler: VoiceHandler | None = None
    endpoint: str | None = None
    autoplay_responses: bool = True
    show_transcripts: bool = False
    max_seconds: int = 120
    max_bytes: int = 15 * 1024 * 1024
    mime_types: tuple[str, ...] = (
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/mp4",
    )

    def __post_init__(self) -> None:
        if self.handler is None and self.endpoint is None:
            raise ValueError("VoiceInput requires a backend `handler` or `endpoint`.")
        if self.handler is not None and self.endpoint is not None:
            raise ValueError("VoiceInput accepts either `handler` or `endpoint`, not both.")
        if self.max_seconds <= 0:
            raise ValueError("VoiceInput max_seconds must be greater than zero.")
        if self.max_bytes <= 0:
            raise ValueError("VoiceInput max_bytes must be greater than zero.")
        if not self.mime_types:
            raise ValueError("VoiceInput requires at least one supported MIME type.")

    @property
    def browser_endpoint(self) -> str:
        return self.endpoint or "/api/audio"


@dataclass(frozen=True, slots=True)
class RichContent:
    markdown: bool = True
    hyperlinks: bool = True
    link_previews: bool = True
    youtube_previews: bool = True
    media_previews: bool = True
    downloads: bool = True
    max_link_previews: int = 3
    video_seek_seconds: int = 5
    max_temporary_files: int = 100
    max_temporary_file_size: int = 25 * 1024 * 1024
    max_temporary_file_bytes: int = 100 * 1024 * 1024

    def __post_init__(self) -> None:
        if self.max_link_previews < 0:
            raise ValueError("RichContent max_link_previews cannot be negative.")
        if self.video_seek_seconds <= 0:
            raise ValueError("RichContent video_seek_seconds must be greater than zero.")
        if self.max_temporary_files <= 0:
            raise ValueError("RichContent max_temporary_files must be greater than zero.")
        if self.max_temporary_file_size <= 0:
            raise ValueError(
                "RichContent max_temporary_file_size must be greater than zero."
            )
        if self.max_temporary_file_bytes < self.max_temporary_file_size:
            raise ValueError(
                "RichContent max_temporary_file_bytes must be at least "
                "max_temporary_file_size."
            )

    def to_dict(self) -> dict[str, bool | int]:
        return {
            _snake_to_camel(name): value
            for name, value in asdict(self).items()
            if not name.startswith("max_temporary_")
        }


@dataclass(frozen=True, slots=True)
class MessageInput:
    max_length: int | None = None
    show_character_count: bool = False

    def __post_init__(self) -> None:
        if self.max_length is not None and self.max_length <= 0:
            raise ValueError("MessageInput max_length must be greater than zero.")

    def to_dict(self) -> dict[str, bool | int | None]:
        return {
            "maxLength": self.max_length,
            "showCharacterCount": self.show_character_count,
        }


@dataclass(frozen=True, slots=True)
class Labels:
    conversation: str = "Conversation"
    conversation_history: str = "Chat history"
    open_conversation: str = "Open conversation"
    empty_title: str = "Start a conversation"
    empty_description: str = "Type a message below. Your conversation will appear here."
    suggested_prompts: str = "Suggested prompts"
    suggested_prompts_description: str = (
        "Selecting a suggestion sends it immediately."
    )
    slash_commands: str = "Available commands"
    slash_commands_description: str = (
        "Use Up and Down Arrow to navigate. Press Enter to send the selected "
        "command. Press Escape to close."
    )
    mobile_slash_commands_description: str = (
        "Swipe through the available commands, then activate one to send it."
    )
    slash_commands_hint: str = "Type slash to browse available commands."
    message: str = "Message"
    placeholder: str = "Type your message"
    send: str = "Send message"
    stop_response: str = "Stop response"
    start_recording: str = "Start voice recording"
    stop_recording: str = "Stop voice recording"
    pause_recording: str = "Pause recording"
    resume_recording: str = "Resume recording"
    discard_recording: str = "Discard recording"
    send_voice_note: str = "Send voice note"
    recording: str = "Recording"
    sending_voice_note: str = "Sending voice note"
    voice_note: str = "Voice note"
    attach_files: str = "Attach files"
    remove_attachment: str = "Remove attachment"
    selected_attachments: str = "Selected attachments"
    sending_attachments: str = "Sending attachments"
    attachments: str = "Attachments"
    preview_file: str = "Preview file"
    download_file: str = "Download file"
    close_preview: str = "Close preview"
    open_link: str = "Open link"
    load_video: str = "Load video"
    external_media_notice: str = "Loading this video shares data with YouTube."
    mute_sounds: str = "Mute sounds"
    enable_sounds: str = "Enable sounds"
    copy_message: str = "Copy message"
    copied: str = "Message copied."
    characters: str = "characters"
    error_title: str = "We're sorry—something went wrong."
    backend_error: str = (
        "We couldn't complete your request right now. The issue has been recorded "
        "for the team. Please try again soon."
    )
    add_connectors: str = "+ Add connectors"
    connectors: str = "Connectors"
    available_connector: str = "Available connector"
    connector_status: str = "Status"
    connector_capabilities: str = "Capabilities"
    confirmation_required: str = "Confirmation required"
    connect: str = "Connect"
    reconnect: str = "Reconnect"
    manage: str = "Manage"
    disconnect: str = "Disconnect"
    cancel: str = "Cancel"
    try_again: str = "Try again"
    close_connectors: str = "Close connectors"
    disconnect_connector: str = "Disconnect {name}?"
    disconnect_warning: str = (
        "The agent will no longer be able to use this connector until you connect "
        "it again."
    )
    status_available: str = "Available"
    status_connected: str = "Connected"
    status_disconnected: str = "Not connected"
    status_reconnect_required: str = "Reconnect required"
    status_unavailable: str = "Status unavailable"
    status_loading: str = "Checking status"
    status_disconnecting: str = "Disconnecting"
    user_name: str = "You"
    composer_help: str = "Press Enter to send. Press Shift and Enter for a new line."
    mobile_composer_help: str = "Enter your message, then activate Send message."

    def to_dict(self) -> dict[str, str]:
        return {
            _snake_to_camel(name): value
            for name, value in asdict(self).items()
        }


def _snake_to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(word.capitalize() for word in rest)


@dataclass(frozen=True, slots=True)
class Shortcuts:
    send_message: str | None = "Enter"
    stop_response: str | None = "Escape"
    focus_history: str | None = "Alt+1"
    focus_messages: str | None = "Alt+2"
    focus_composer: str | None = "Alt+E"
    open_attachments: str | None = "Alt+A"
    toggle_recording: str | None = None
    toggle_sounds: str | None = None
    copy_last_message: str | None = None
    next_theme: str | None = None

    def __post_init__(self) -> None:
        configured: dict[str, str] = {}
        for item in fields(self):
            shortcut = getattr(self, item.name)
            if shortcut is None:
                continue
            normalized = _normalize_shortcut(shortcut)
            if normalized in configured:
                other = configured[normalized]
                raise ValueError(
                    f"Keyboard shortcut {shortcut!r} is assigned to both "
                    f"{other!r} and {item.name!r}."
                )
            configured[normalized] = item.name

    def to_dict(self) -> dict[str, str | None]:
        return {
            _snake_to_camel(name): value
            for name, value in asdict(self).items()
        }


def _normalize_shortcut(shortcut: str) -> str:
    parts = [part.strip() for part in shortcut.split("+")]
    if not parts or any(not part for part in parts):
        raise ValueError(f"Invalid keyboard shortcut {shortcut!r}.")

    modifiers = {"alt", "control", "ctrl", "meta", "shift"}
    aliases = {"ctrl": "control"}
    key = parts[-1].lower()
    if key in modifiers:
        raise ValueError(f"Keyboard shortcut requires a non-modifier key: {shortcut!r}.")
    if any(part.lower() not in modifiers for part in parts[:-1]):
        raise ValueError(f"Invalid keyboard shortcut modifier in {shortcut!r}.")
    normalized_modifiers = [
        aliases.get(part.lower(), part.lower()) for part in parts[:-1]
    ]
    if len(set(normalized_modifiers)) != len(normalized_modifiers):
        raise ValueError(f"Keyboard shortcut modifiers cannot repeat: {shortcut!r}.")

    safe_unmodified = {"enter", "escape"} | {f"f{number}" for number in range(1, 13)}
    if len(parts) == 1 and key not in safe_unmodified:
        raise ValueError(
            "Global single-key shortcuts require a modifier to avoid conflicts "
            f"with typing and assistive technology: {shortcut!r}."
        )
    return "+".join([*sorted(normalized_modifiers), key])

