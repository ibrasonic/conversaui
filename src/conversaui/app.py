from __future__ import annotations

import inspect
import json
import logging
import mimetypes
import threading
import time
import webbrowser
from collections import OrderedDict
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse
from urllib.request import urlopen
from uuid import uuid4

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartException
from starlette.requests import Request
from starlette.responses import (
    FileResponse,
    JSONResponse,
    PlainTextResponse,
    Response,
    StreamingResponse,
)
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.types import Message as ASGIMessage

from conversaui.attachments import (
    AttachmentInput,
    AttachmentUpload,
    sanitize_attachment_filename,
    validate_attachment_content,
)
from conversaui.config import (
    AudioUpload,
    Conversation,
    ConversationHistory,
    Labels,
    MessageInput,
    RichContent,
    Shortcuts,
    Sound,
    Sounds,
    VoiceInput,
    VoiceNote,
)
from conversaui.connectors import Connectors
from conversaui.forms import (
    ChatForm,
    FormSettings,
    FormSubmission,
    validate_form_values,
)
from conversaui.handlers import (
    ChatHandler,
    ResponsePart,
    iterate_handler,
    iterate_response,
)
from conversaui.media import ChatFile
from conversaui.protocol import Event, EventType, Message
from conversaui.slash_commands import SlashCommand, validate_slash_commands
from conversaui.suggestions import SuggestedPrompt, validate_suggested_prompts
from conversaui.theme import BUILT_IN_THEMES, Theme

logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).parent / "static"
DEFAULT_SOUNDS_DIR = Path(__file__).parent / "default_sounds"
MAX_GENERATED_AUDIO_ASSETS = 100


class RequestTooLargeError(Exception):
    pass


class InvalidContentLengthError(Exception):
    pass


@dataclass(slots=True)
class _PendingForm:
    form: ChatForm
    expires_at: float
    claimed: bool = False


class Chat:
    def __init__(
        self,
        handler: ChatHandler,
        *,
        title: str = "ConversaUI",
        description: str = "",
        theme: str | Theme = "professional",
        logo: str | Path | None = None,
        sounds: Sounds | dict[str, str | Path | Sound] | None = None,
        voice: VoiceInput | None = None,
        attachments: AttachmentInput | None = None,
        rich_content: RichContent | None = None,
        message_input: MessageInput | None = None,
        form_settings: FormSettings | None = None,
        connectors: Connectors | None = None,
        suggested_prompts: Sequence[SuggestedPrompt] = (),
        slash_commands: Sequence[SlashCommand] = (),
        conversation_history: ConversationHistory | None = None,
        labels: Labels | None = None,
        show_theme_picker: bool = True,
        show_copy_button: bool = True,
        show_sound_toggle: bool = True,
        shortcuts: Shortcuts | None = None,
    ) -> None:
        self.handler = handler
        self.title = title
        self.description = description
        self.theme = theme if isinstance(theme, Theme) else Theme(theme)
        self.logo = Path(logo).resolve() if logo else None
        self.sounds = _resolve_sounds(sounds)
        self.voice = voice
        self.attachments = attachments
        self.rich_content = rich_content or RichContent()
        self.message_input = message_input or MessageInput()
        self.form_settings = form_settings or FormSettings()
        self.connectors = connectors
        self.suggested_prompts = validate_suggested_prompts(
            suggested_prompts,
            message_max_length=self.message_input.max_length,
        )
        self.slash_commands = validate_slash_commands(
            slash_commands,
            message_max_length=self.message_input.max_length,
        )
        self.conversation_history = conversation_history
        self.labels = labels or Labels()
        self.show_theme_picker = show_theme_picker
        self.show_copy_button = show_copy_button
        self.show_sound_toggle = show_sound_toggle
        self.shortcuts = shortcuts or Shortcuts()
        self._generated_audio: OrderedDict[str, VoiceNote] = OrderedDict()
        self._generated_files: OrderedDict[str, ChatFile] = OrderedDict()
        self._generated_file_bytes = 0
        self._pending_forms: OrderedDict[str, _PendingForm] = OrderedDict()
        self._form_lock = threading.Lock()
        self._validate_assets()
        self.app = self._create_app()

    def _validate_assets(self) -> None:
        assets = [
            asset
            for asset in [self.logo, *(sound.path for sound in self.sounds.values())]
            if asset
        ]
        missing = [str(asset) for asset in assets if not asset.is_file()]
        if missing:
            raise FileNotFoundError(f"ConversaUI asset files do not exist: {', '.join(missing)}")

    def _create_app(self) -> Starlette:
        if not (STATIC_DIR / "index.html").is_file():
            raise RuntimeError(
                "ConversaUI frontend assets are missing. Run `npm run build` in `frontend`."
            )

        routes = [
            Route("/", self._index, methods=["GET"]),
            Route("/api/config", self._config, methods=["GET"]),
            Route("/api/conversations", self._conversations, methods=["GET"]),
            Route("/api/chat", self._chat, methods=["POST"]),
            Route(
                "/api/forms/{form_id:str}/submit",
                self._form_submit,
                methods=["POST"],
            ),
            Route("/api/audio", self._audio, methods=["POST"]),
            Route("/api/attachments", self._attachments, methods=["POST"]),
            Route(
                "/api/audio-output/{asset_id:str}",
                self._audio_output,
                methods=["GET"],
            ),
            Route(
                "/api/file-output/{asset_id:str}",
                self._file_output,
                methods=["GET"],
            ),
            Route("/assets/brand/{name:str}", self._asset, methods=["GET"]),
            Mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend"),
        ]
        return Starlette(routes=routes)

    async def _index(self, request: Request) -> FileResponse:
        del request
        return FileResponse(
            STATIC_DIR / "index.html",
            headers={"Cache-Control": "no-cache"},
        )

    async def _config(self, request: Request) -> JSONResponse:
        del request
        return JSONResponse(
            {
                "title": self.title,
                "description": self.description,
                "theme": self.theme.name,
                "themeTokens": self.theme.css_tokens(),
                "themes": BUILT_IN_THEMES,
                "showThemePicker": self.show_theme_picker,
                "showCopyButton": self.show_copy_button,
                "showSoundToggle": self.show_sound_toggle,
                "logo": "/assets/brand/logo" if self.logo else None,
                "sounds": {
                    name: {
                        "url": f"/assets/brand/sound-{name}",
                        "volume": sound.volume,
                    }
                    for name, sound in self.sounds.items()
                },
                "voice": (
                    {
                        "enabled": True,
                        "endpoint": self.voice.browser_endpoint,
                        "autoplayResponses": self.voice.autoplay_responses,
                        "showTranscripts": self.voice.show_transcripts,
                        "maxSeconds": self.voice.max_seconds,
                        "mimeTypes": self.voice.mime_types,
                    }
                    if self.voice
                    else {"enabled": False}
                ),
                "attachments": (
                    {
                        "enabled": True,
                        "endpoint": self.attachments.browser_endpoint,
                        "maxFiles": self.attachments.max_files,
                        "maxFileSize": self.attachments.max_file_size,
                        "maxTotalSize": self.attachments.max_total_size,
                        "mimeTypes": self.attachments.mime_types,
                    }
                    if self.attachments
                    else {"enabled": False}
                ),
                "richContent": self.rich_content.to_dict(),
                "messageInput": self.message_input.to_dict(),
                "connectors": (
                    self.connectors.to_dict()
                    if self.connectors
                    else {"enabled": False, "providers": []}
                ),
                "suggestedPrompts": [
                    prompt.to_dict() for prompt in self.suggested_prompts
                ],
                "slashCommands": [
                    command.to_dict() for command in self.slash_commands
                ],
                "conversationHistory": {
                    "enabled": self.conversation_history is not None,
                },
                "labels": self.labels.to_dict(),
                "shortcuts": self.shortcuts.to_dict(),
            }
        )

    async def _conversations(self, request: Request) -> JSONResponse:
        del request
        if self.conversation_history is None:
            return JSONResponse(
                {"error": "No conversation history backend is configured."},
                status_code=404,
            )

        try:
            loader = self.conversation_history.loader
            if inspect.iscoroutinefunction(loader):
                result = await loader()
            else:
                result = await run_in_threadpool(loader)
            if inspect.isawaitable(result):
                result = await result
            if not isinstance(result, Sequence) or isinstance(result, (str, bytes)):
                raise TypeError("Conversation history loaders must return a sequence.")
            if not all(isinstance(item, Conversation) for item in result):
                raise TypeError(
                    "Conversation history loaders must return Conversation objects."
                )
            ids = [conversation.id for conversation in result]
            if len(ids) != len(set(ids)):
                raise ValueError("Conversation history ids must be unique.")
        except Exception:
            logger.exception("ConversaUI conversation history loader failed")
            return JSONResponse(
                {"error": self.labels.backend_error},
                status_code=500,
            )

        return JSONResponse(
            [
                {
                    "id": conversation.id,
                    "title": conversation.title,
                    "messages": [
                        {"role": message.role, "content": message.content}
                        for message in conversation.messages
                    ],
                }
                for conversation in result
            ]
        )

    async def _asset(self, request: Request) -> FileResponse | PlainTextResponse:
        name = request.path_params["name"]
        if name == "logo" and self.logo:
            return FileResponse(self.logo)
        if name.startswith("sound-"):
            sound = self.sounds.get(name.removeprefix("sound-"))
            if sound:
                return FileResponse(sound.path)
        return PlainTextResponse("Asset not found.", status_code=404)

    async def _audio_output(
        self,
        request: Request,
    ) -> FileResponse | Response | PlainTextResponse:
        note = self._generated_audio.get(request.path_params["asset_id"])
        if note is None:
            return PlainTextResponse("Audio not found.", status_code=404)

        self._generated_audio.move_to_end(request.path_params["asset_id"])
        if isinstance(note.source, bytes):
            return Response(
                note.source,
                media_type=note.content_type or "application/octet-stream",
                headers={"Cache-Control": "private, max-age=3600"},
            )
        return FileResponse(
            Path(note.source),
            media_type=note.content_type or _audio_content_type(note.source),
            headers={"Cache-Control": "private, max-age=3600"},
        )

    async def _file_output(
        self,
        request: Request,
    ) -> FileResponse | Response | PlainTextResponse:
        chat_file = self._generated_files.get(request.path_params["asset_id"])
        if chat_file is None:
            return PlainTextResponse("File not found.", status_code=404)

        self._generated_files.move_to_end(request.path_params["asset_id"])
        download = request.query_params.get("download") == "1"
        disposition = "attachment" if download or not chat_file.previewable else "inline"
        headers = {
            "Cache-Control": "private, no-store",
            "Content-Disposition": _content_disposition(disposition, chat_file.filename),
            "X-Content-Type-Options": "nosniff",
        }
        if isinstance(chat_file.source, bytes):
            return Response(
                chat_file.source,
                media_type=chat_file.content_type,
                headers=headers,
            )
        return FileResponse(
            chat_file.source,
            media_type=chat_file.content_type,
            headers=headers,
        )

    async def _audio(self, request: Request) -> JSONResponse | StreamingResponse:
        if not self.voice or not self.voice.handler:
            return JSONResponse(
                {"error": "No local audio backend is configured."},
                status_code=404,
            )

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                declared_length = int(content_length)
            except ValueError:
                return JSONResponse(
                    {"error": "Audio Content-Length must be an integer."},
                    status_code=400,
                )
            if declared_length > self.voice.max_bytes:
                return JSONResponse(
                    {"error": f"Audio upload exceeds {self.voice.max_bytes} bytes."},
                    status_code=413,
                )

        try:
            async with request.form(
                max_files=1,
                max_fields=1,
                max_part_size=self.voice.max_bytes,
            ) as form:
                audio = form.get("audio")
                history_json = form.get("history", "[]")
                if not isinstance(audio, UploadFile):
                    return JSONResponse(
                        {"error": "Multipart field `audio` must contain a file."},
                        status_code=422,
                    )
                if not isinstance(history_json, str):
                    return JSONResponse(
                        {"error": "Multipart field `history` must contain JSON text."},
                        status_code=422,
                    )
                content = await audio.read(self.voice.max_bytes + 1)
                upload = AudioUpload(
                    content=content,
                    content_type=audio.content_type or "application/octet-stream",
                    filename=audio.filename or "voice-note",
                )
        except MultiPartException as error:
            return JSONResponse({"error": str(error)}, status_code=413)
        except HTTPException as error:
            return JSONResponse({"error": str(error.detail)}, status_code=413)

        if not upload.content:
            return JSONResponse({"error": "Voice note is empty."}, status_code=422)
        if upload.content_type not in self.voice.mime_types:
            return JSONResponse(
                {"error": f"Unsupported voice-note MIME type: {upload.content_type}."},
                status_code=415,
            )
        if len(upload.content) > self.voice.max_bytes:
            return JSONResponse(
                {"error": f"Voice note exceeds {self.voice.max_bytes} bytes."},
                status_code=413,
            )
        try:
            history = _parse_history(json.loads(history_json))
        except (json.JSONDecodeError, ValueError) as error:
            return JSONResponse({"error": f"Invalid voice-note history: {error}"}, status_code=422)

        return StreamingResponse(
            self._voice_events(upload, history),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def _voice_events(
        self,
        upload: AudioUpload,
        history: Sequence[Message],
    ) -> AsyncIterator[str]:
        run_id = str(uuid4())
        yield Event(EventType.RUN_STARTED, run_id, {"input": "voice"}).to_sse()
        try:
            handler = self.voice.handler if self.voice else None
            if handler is None:
                raise RuntimeError("No voice-note backend is configured.")
            async for part in iterate_handler(handler, upload, history):
                yield self._response_event(run_id, part)
        except Exception:
            logger.exception(
                "ConversaUI voice-note handler failed (run %s)",
                run_id,
            )
            yield Event(
                EventType.RUN_ERROR,
                run_id,
                {"message": self.labels.backend_error},
            ).to_sse()
            return
        yield Event(EventType.RUN_FINISHED, run_id, {}).to_sse()

    async def _attachments(
        self,
        request: Request,
    ) -> JSONResponse | StreamingResponse:
        attachment_input = self.attachments
        if not attachment_input or not attachment_input.handler:
            return JSONResponse(
                {"error": "No local attachment backend is configured."},
                status_code=404,
            )

        request_limit = attachment_input.max_total_size + 256 * 1024
        try:
            buffered_request = await _buffer_request(request, request_limit)
            async with buffered_request.form(
                max_files=attachment_input.max_files,
                max_fields=2,
                max_part_size=attachment_input.max_file_size,
            ) as form:
                message = form.get("message", "")
                history_json = form.get("history", "[]")
                files = form.getlist("attachments")
                if not isinstance(message, str):
                    return JSONResponse(
                        {"error": "Multipart field `message` must contain text."},
                        status_code=422,
                    )
                message = message.strip()
                if (
                    self.message_input.max_length is not None
                    and len(message) > self.message_input.max_length
                ):
                    return JSONResponse(
                        {
                            "error": (
                                "`message` cannot exceed "
                                f"{self.message_input.max_length} characters."
                            )
                        },
                        status_code=422,
                    )
                if not isinstance(history_json, str):
                    return JSONResponse(
                        {"error": "Multipart field `history` must contain JSON text."},
                        status_code=422,
                    )
                upload_files: list[UploadFile] = []
                for item in files:
                    if not isinstance(item, UploadFile):
                        return JSONResponse(
                            {
                                "error": (
                                    "Multipart field `attachments` must contain only "
                                    "files."
                                )
                            },
                            status_code=422,
                        )
                    upload_files.append(item)
                if not upload_files:
                    return JSONResponse(
                        {
                            "error": (
                                "Multipart field `attachments` must contain at least "
                                "one file."
                            )
                        },
                        status_code=422,
                    )

                uploads: list[AttachmentUpload] = []
                total_size = 0
                for item in upload_files:
                    content = await item.read(attachment_input.max_file_size + 1)
                    content_type = (
                        item.content_type or "application/octet-stream"
                    ).split(";", 1)[0].strip().lower()
                    filename = sanitize_attachment_filename(item.filename)

                    if not content:
                        return JSONResponse(
                            {"error": f"Attachment {filename!r} is empty."},
                            status_code=422,
                        )
                    if len(content) > attachment_input.max_file_size:
                        return JSONResponse(
                            {
                                "error": (
                                    f"Attachment {filename!r} exceeds "
                                    f"{attachment_input.max_file_size} bytes."
                                )
                            },
                            status_code=413,
                        )
                    if content_type not in attachment_input.mime_types:
                        return JSONResponse(
                            {
                                "error": (
                                    f"Unsupported attachment MIME type: {content_type}."
                                )
                            },
                            status_code=415,
                        )
                    if not validate_attachment_content(content, content_type):
                        return JSONResponse(
                            {
                                "error": (
                                    f"Attachment {filename!r} content does not match "
                                    f"its declared MIME type {content_type}."
                                )
                            },
                            status_code=415,
                        )

                    total_size += len(content)
                    if total_size > attachment_input.max_total_size:
                        return JSONResponse(
                            {
                                "error": (
                                    "Combined attachments exceed "
                                    f"{attachment_input.max_total_size} bytes."
                                )
                            },
                            status_code=413,
                        )
                    uploads.append(
                        AttachmentUpload(
                            content=content,
                            content_type=content_type,
                            filename=filename,
                        )
                    )
        except RequestTooLargeError:
            return JSONResponse(
                {"error": f"Attachment request exceeds {request_limit} bytes."},
                status_code=413,
            )
        except InvalidContentLengthError:
            return JSONResponse(
                {"error": "Attachment Content-Length must be an integer."},
                status_code=400,
            )
        except MultiPartException as error:
            return JSONResponse({"error": str(error)}, status_code=413)
        except HTTPException as error:
            return JSONResponse({"error": str(error.detail)}, status_code=413)

        try:
            history = _parse_history(json.loads(history_json))
        except (json.JSONDecodeError, ValueError) as error:
            return JSONResponse(
                {"error": f"Invalid attachment history: {error}"},
                status_code=422,
            )

        return StreamingResponse(
            self._attachment_events(message, uploads, history),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def _attachment_events(
        self,
        message: str,
        uploads: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> AsyncIterator[str]:
        run_id = str(uuid4())
        yield Event(
            EventType.RUN_STARTED,
            run_id,
            {"input": "attachments", "fileCount": len(uploads)},
        ).to_sse()
        try:
            handler = self.attachments.handler if self.attachments else None
            if handler is None:
                raise RuntimeError("No attachment backend is configured.")
            async for part in iterate_handler(handler, message, uploads, history):
                yield self._response_event(run_id, part)
        except Exception:
            logger.exception(
                "ConversaUI attachment handler failed (run %s)",
                run_id,
            )
            yield Event(
                EventType.RUN_ERROR,
                run_id,
                {"message": self.labels.backend_error},
            ).to_sse()
            return
        yield Event(EventType.RUN_FINISHED, run_id, {}).to_sse()

    async def _chat(self, request: Request) -> StreamingResponse | JSONResponse:
        try:
            raw_payload: Any = await request.json()
        except ValueError:
            return JSONResponse({"error": "Request body must be valid JSON."}, status_code=400)
        if not isinstance(raw_payload, dict):
            return JSONResponse(
                {"error": "Request body must be a JSON object."},
                status_code=422,
            )
        payload: dict[str, Any] = raw_payload

        message = payload.get("message")
        if not isinstance(message, str) or not message.strip():
            return JSONResponse(
                {"error": "`message` must be a non-empty string."},
                status_code=422,
            )

        try:
            history = _parse_history(payload.get("history", []))
        except ValueError as error:
            return JSONResponse({"error": str(error)}, status_code=422)

        message = message.strip()
        if (
            self.message_input.max_length is not None
            and len(message) > self.message_input.max_length
        ):
            return JSONResponse(
                {
                    "error": (
                        "`message` cannot exceed "
                        f"{self.message_input.max_length} characters."
                    )
                },
                status_code=422,
            )

        return StreamingResponse(
            self._events(message, history),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def _events(
        self,
        message: str,
        history: Sequence[Message],
    ) -> AsyncIterator[str]:
        run_id = str(uuid4())
        yield Event(EventType.RUN_STARTED, run_id, {}).to_sse()
        try:
            async for part in iterate_response(self.handler, message, history):
                yield self._response_event(run_id, part)
        except Exception:
            logger.exception(
                "ConversaUI chat handler failed (run %s)",
                run_id,
            )
            yield Event(
                EventType.RUN_ERROR,
                run_id,
                {"message": self.labels.backend_error},
            ).to_sse()
            return
        yield Event(EventType.RUN_FINISHED, run_id, {}).to_sse()

    async def _form_submit(
        self,
        request: Request,
    ) -> JSONResponse | StreamingResponse:
        try:
            buffered_request = await _buffer_request(
                request,
                self.form_settings.max_submission_bytes,
            )
            body = await buffered_request.body()
        except RequestTooLargeError:
            return JSONResponse(
                {"error": "Form submission is too large."},
                status_code=413,
            )
        except InvalidContentLengthError:
            return JSONResponse(
                {"error": "Form Content-Length must be an integer."},
                status_code=400,
            )
        try:
            raw_payload: Any = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JSONResponse(
                {"error": "Request body must be valid JSON."},
                status_code=400,
            )
        if not isinstance(raw_payload, dict):
            return JSONResponse(
                {"error": "Request body must be a JSON object."},
                status_code=422,
            )

        form_id = request.path_params["form_id"]
        with self._form_lock:
            pending = self._pending_forms.get(form_id)
            if pending is None:
                return JSONResponse(
                    {"error": "This form is unavailable or has expired."},
                    status_code=404,
                )
            if time.monotonic() >= pending.expires_at:
                del self._pending_forms[form_id]
                return JSONResponse(
                    {"error": "This form has expired. Request a new form."},
                    status_code=410,
                )
            if pending.claimed:
                return JSONResponse(
                    {"error": "This form has already been submitted."},
                    status_code=409,
                )
            try:
                values, errors = validate_form_values(
                    pending.form,
                    raw_payload.get("values"),
                )
            except ValueError as error:
                return JSONResponse({"error": str(error)}, status_code=422)
            if errors:
                return JSONResponse(
                    {
                        "error": "Review the highlighted fields.",
                        "fieldErrors": errors,
                    },
                    status_code=422,
                )
            pending.claimed = True
            form = pending.form

        submission = FormSubmission(form.name, values)
        return StreamingResponse(
            self._form_events(form, submission),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def _form_events(
        self,
        form: ChatForm,
        submission: FormSubmission,
    ) -> AsyncIterator[str]:
        run_id = str(uuid4())
        yield Event(
            EventType.RUN_STARTED,
            run_id,
            {"input": "form", "formName": form.name},
        ).to_sse()
        try:
            async for part in iterate_handler(form.handler, submission):
                yield self._response_event(run_id, part)
        except Exception:
            logger.exception(
                "ConversaUI form handler failed (run %s)",
                run_id,
            )
            yield Event(
                EventType.RUN_ERROR,
                run_id,
                {"message": self.labels.backend_error},
            ).to_sse()
            return
        yield Event(EventType.RUN_FINISHED, run_id, {}).to_sse()

    def _response_event(self, run_id: str, part: ResponsePart) -> str:
        if isinstance(part, str):
            return Event(EventType.TEXT_DELTA, run_id, {"text": part}).to_sse()

        if isinstance(part, ChatForm):
            form_id = str(uuid4())
            now = time.monotonic()
            with self._form_lock:
                expired = [
                    pending_id
                    for pending_id, pending in self._pending_forms.items()
                    if now >= pending.expires_at
                ]
                for pending_id in expired:
                    del self._pending_forms[pending_id]
                self._pending_forms[form_id] = _PendingForm(
                    form=part,
                    expires_at=now + self.form_settings.expires_after_seconds,
                )
                while (
                    len(self._pending_forms) > self.form_settings.max_active_forms
                ):
                    self._pending_forms.popitem(last=False)
            return Event(
                EventType.FORM_MESSAGE,
                run_id,
                part.to_dict(form_id),
            ).to_sse()

        if isinstance(part, ChatFile):
            if part.size > self.rich_content.max_temporary_file_size:
                raise ValueError(
                    f"ChatFile {part.filename!r} exceeds the configured "
                    f"{self.rich_content.max_temporary_file_size} byte limit."
                )
            asset_id = str(uuid4())
            self._generated_files[asset_id] = part
            if isinstance(part.source, bytes):
                self._generated_file_bytes += part.size
            self._generated_files.move_to_end(asset_id)
            while (
                len(self._generated_files) > self.rich_content.max_temporary_files
                or self._generated_file_bytes
                > self.rich_content.max_temporary_file_bytes
            ):
                _, removed = self._generated_files.popitem(last=False)
                if isinstance(removed.source, bytes):
                    self._generated_file_bytes -= removed.size
            url = f"/api/file-output/{asset_id}"
            return Event(
                EventType.FILE_MESSAGE,
                run_id,
                {
                    "url": url,
                    "downloadUrl": f"{url}?download=1",
                    "filename": part.filename,
                    "contentType": part.content_type,
                    "size": part.size,
                    "label": part.label,
                    "previewable": part.previewable,
                },
            ).to_sse()

        source = part.source
        if isinstance(source, str) and urlparse(source).scheme in {"http", "https"}:
            url = source
        else:
            path = Path(source) if not isinstance(source, bytes) else None
            if path is not None and not path.is_file():
                raise FileNotFoundError(f"VoiceNote audio file does not exist: {path}")
            asset_id = str(uuid4())
            self._generated_audio[asset_id] = part
            self._generated_audio.move_to_end(asset_id)
            while len(self._generated_audio) > MAX_GENERATED_AUDIO_ASSETS:
                self._generated_audio.popitem(last=False)
            url = f"/api/audio-output/{asset_id}"

        return Event(
            EventType.AUDIO_MESSAGE,
            run_id,
            {
                "url": url,
                "contentType": part.content_type or _audio_content_type(source),
                "transcript": part.transcript,
                "inputTranscript": part.input_transcript,
                "label": part.label,
            },
        ).to_sse()

    def launch(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 7860,
        open_browser: bool = True,
    ) -> None:
        import uvicorn

        if open_browser:
            browser_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
            formatted_host = (
                f"[{browser_host}]" if ":" in browser_host else browser_host
            )
            url = f"http://{formatted_host}:{port}/"
            threading.Thread(
                target=_open_browser_when_ready,
                args=(url,),
                daemon=True,
                name="conversaui-browser",
            ).start()
        uvicorn.run(self.app, host=host, port=port)


def _parse_history(value: object) -> list[Message]:
    if not isinstance(value, list):
        raise ValueError("`history` must be a list of message objects.")

    history: list[Message] = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError("Each history item must be an object.")
        role = item.get("role")
        content = item.get("content")
        if role not in {"user", "assistant"} or not isinstance(content, str):
            raise ValueError(
                "Each history item requires role `user` or `assistant` and string content."
            )
        history.append(Message(role=role, content=content))
    return history


async def _buffer_request(request: Request, max_bytes: int) -> Request:
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            declared_length = int(content_length)
        except ValueError as error:
            raise InvalidContentLengthError from error
        if declared_length > max_bytes:
            raise RequestTooLargeError

    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > max_bytes:
            raise RequestTooLargeError

    sent = False

    async def receive() -> ASGIMessage:
        nonlocal sent
        if sent:
            return {"type": "http.request", "body": b"", "more_body": False}
        sent = True
        return {
            "type": "http.request",
            "body": bytes(body),
            "more_body": False,
        }

    return Request(request.scope, receive)


def _resolve_sounds(
    value: Sounds | dict[str, str | Path | Sound] | None,
) -> dict[str, Sound]:
    if value is None:
        return {
            "sent": Sound(DEFAULT_SOUNDS_DIR / "sent.mp3", volume=0.55),
            "received": Sound(DEFAULT_SOUNDS_DIR / "received.mp3", volume=0.65),
            "error": Sound(DEFAULT_SOUNDS_DIR / "error.mp3"),
            "recording_start": Sound(DEFAULT_SOUNDS_DIR / "recording-start.mp3"),
            "recording_stop": Sound(DEFAULT_SOUNDS_DIR / "recording-stop.mp3"),
        }
    if isinstance(value, Sounds):
        return value.resolved()

    allowed = {field.name for field in fields(Sounds)}
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"Unknown sound events: {', '.join(sorted(unknown))}.")
    return {
        name: sound if isinstance(sound, Sound) else Sound(sound)
        for name, sound in value.items()
    }


def _audio_content_type(source: bytes | str | Path) -> str | None:
    if isinstance(source, bytes):
        return None
    return mimetypes.guess_type(str(source))[0]


def _content_disposition(disposition: str, filename: str) -> str:
    ascii_name = "".join(
        character if 32 <= ord(character) < 127 and character not in {'"', "\\"} else "_"
        for character in filename
    )
    encoded_name = quote(filename, safe="")
    return (
        f"{disposition}; filename=\"{ascii_name or 'download'}\"; "
        f"filename*=UTF-8''{encoded_name}"
    )


def _open_browser_when_ready(
    url: str,
    *,
    attempts: int = 80,
    delay: float = 0.1,
) -> None:
    for _ in range(attempts):
        try:
            with urlopen(url, timeout=0.25):
                pass
        except OSError:
            time.sleep(delay)
            continue

        try:
            opened = webbrowser.open(url)
        except webbrowser.Error:
            logger.exception("ConversaUI could not open the default browser")
            return
        if not opened:
            logger.warning("ConversaUI could not find a browser to open %s", url)
        return

    logger.warning("ConversaUI did not open a browser because %s was not ready.", url)

