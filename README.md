# ConversaUI

**Any agent. One accessible UI.**

ConversaUI is a backend-independent UI layer for conversational AI. Bring a normal
function, async function, generator, async generator, or remote backend and get a
polished web interface without adopting a specific agent framework.

> **Project status:** 1.x stable. Public APIs follow semantic versioning and the
> compatibility policy in [COMPATIBILITY.md](docs/COMPATIBILITY.md).

## Quick start

```bash
pip install conversaui
```

```python
import conversaui as ui

def reply(message, history):
    return "Welcome to IBRASONIC Academy!"

ui.Chat(reply).launch()
```

`launch()` opens the app in the system's default browser after the local server is
ready. Use `launch(open_browser=False)` for headless servers and containers.

## Themes and branding

```python
theme = ui.Theme("ocean", {"primary": "#004f59", "radius": "10px"})
sounds = ui.Sounds(
    sent="sent.mp3",
    received="received.mp3",
    error="error.mp3",
    recording_start=ui.Sound("recording-start.mp3", volume=0.6),
    recording_stop=ui.Sound("recording-stop.mp3", volume=0.8),
)

ui.Chat(
    reply,
    title="IBRASONIC Academy",
    theme=theme,
    logo="logo.png",
    sounds=sounds,
).launch()
```

ConversaUI includes default sent, received, error, recording-start, and
recording-stop sounds. Pass `Sounds(...)` only when you want to replace the
defaults with your own sound set.

Built-in themes are `professional`, `midnight`, `ocean`, `forest`, `sunset`,
and `high-contrast`.

## Voice notes

ConversaUI records, displays, plays, and uploads voice-note messages. Your backend
may transcribe the audio and continue any agent logic. The transcript is not inserted
into the message box. Backend-provided transcripts remain internal by default.

```python
import conversaui as ui

def handle_voice_note(upload: ui.AudioUpload, history) -> str:
    transcript = my_transcription_backend(upload.content, upload.content_type)
    return my_agent.run(transcript, history=history)

ui.Chat(
    reply,
    voice=ui.VoiceInput(
        handler=handle_voice_note,
        max_seconds=90,
    ),
    sounds=ui.Sounds(
        recording_start="recording-start.mp3",
        recording_stop="recording-stop.mp3",
    ),
).launch()
```

Use `VoiceInput(endpoint="https://api.example.com/voice-note")` when the backend is
hosted separately. The endpoint receives multipart fields named `audio` and `history`
and returns the same Server-Sent Event stream as a text message.

Assistant audio uses native playback controls and starts automatically by default.
Set `autoplay_responses=False` when users should press Play themselves.

Voice transcripts remain available to backend conversation history but are not shown
in the interface by default. Set `show_transcripts=True` only when both user and
assistant voice-note transcripts should be visible.

Response completion preserves the user's current focus. The composer keeps focus when
the user remains there, but ConversaUI does not move focus back from the message list
or another control.

Your text or voice handler can return a playable assistant voice note from any TTS
backend. ConversaUI displays the audio; it does not generate speech:

```python
def reply(message, history):
    speech_bytes = my_tts_backend(message)
    return ui.VoiceNote(
        speech_bytes,
        content_type="audio/mpeg",
        transcript="The text spoken in this response",
        input_transcript="The recognized text from the user's recording",
        label="Assistant voice reply",
    )
```

`VoiceNote` accepts audio bytes, a local audio file, or an HTTP/HTTPS URL. The optional
`transcript` and `input_transcript` values preserve the assistant and user speech for
later backend calls. They are displayed only when `show_transcripts=True`. Voice notes
use accessible native playback controls and do not show text-copy buttons.

## Attachments

Attachments are opt-in. ConversaUI provides an accessible file picker, selected-file
cards, removal controls, upload states, and a bounded multipart endpoint. It passes
validated bytes to your backend without parsing, rendering, storing, or executing
file contents.

```python
import conversaui as ui

def handle_attachments(message, attachments, history):
    results = [
        my_document_backend.process(
            attachment.content,
            content_type=attachment.content_type,
            filename=attachment.filename,
        )
        for attachment in attachments
    ]
    return my_agent.run(message, documents=results, history=history)

ui.Chat(
    reply,
    attachments=ui.AttachmentInput(
        handler=handle_attachments,
        max_files=3,
        max_file_size=10 * 1024 * 1024,
        max_total_size=20 * 1024 * 1024,
        mime_types=("image/png", "image/jpeg", "application/pdf", "text/plain"),
    ),
).launch()
```

`AttachmentUpload` provides immutable `content`, `content_type`, `filename`, and
`size` values. Local attachment endpoints enforce the configured file count,
per-file size, combined size, MIME allowlist, safe display filenames, and content
signatures. The built-in validated types are PNG, JPEG, PDF, and UTF-8 plain text.
Archives, HTML, SVG, executables, and Office documents are rejected.

Use `AttachmentInput(endpoint="https://api.example.com/attachments")` for a remote
backend. The endpoint receives multipart fields named `message`, `history`, and one
or more `attachments`, and returns the normal Server-Sent Event stream. Remote
backends must independently enforce all limits and validation.

ConversaUI does not provide malware scanning, document parsing, authorization,
per-user quotas, permanent storage, retention policies, or prompt-injection
protection. Treat every attachment as untrusted data and perform those controls in
the application before sending content to a model or external service.

Copy buttons appear on every text message by default. Hide them with:

```python
ui.Chat(reply, show_copy_button=False).launch()
```

## Keyboard shortcuts

Shortcuts are optional and exposed to assistive technology through concise,
natural-language control descriptions. Global character shortcuts require a modifier.

```python
shortcuts = ui.Shortcuts(
    send_message="Control+Enter",
    stop_response="Escape",
    focus_history="Alt+1",
    focus_messages="Alt+2",
    focus_composer="Alt+E",
    open_attachments="Alt+A",
    toggle_recording="Alt+R",
    toggle_sounds="Alt+M",
    copy_last_message="Control+Shift+C",
    next_theme="Alt+T",
)

ui.Chat(reply, shortcuts=shortcuts).launch()
```

Messages form a keyboard-navigable list. Alt+2 focuses the active message;
Up/Down, Home, and End move through messages. Enter or Space toggles a focused
voice note. Alt+E returns to the editor.

Conversation history is optional and supplied by your backend:

```python
def load_conversations():
    return [
        ui.Conversation(
            "lesson-1",
            "First lesson",
            [
                ui.Message(role="user", content="Hello"),
                ui.Message(role="assistant", content="Welcome!"),
            ],
        )
    ]

ui.Chat(
    reply,
    conversation_history=ui.ConversationHistory(load_conversations),
).launch()
```

When configured and non-empty, history appears as a native combobox. Alt+1
focuses it, selecting a conversation replaces the complete message list, and
Enter returns focus to the editor. Without a history backend—or when it returns
no conversations—the history control is not rendered.

## Streaming

```python
import conversaui as ui

async def reply(message, history):
    async for token in my_agent.stream(message):
        yield token

ui.Chat(reply, theme="midnight").launch()
```

## Design commitments

- WCAG 2.2 AA-oriented components and interaction patterns
- Reliable keyboard focus and screen-reader announcements
- Framework-independent sync, async, and streaming handlers
- No model, agent-framework, RAG, tool, or speech-processing dependencies
- Professional built-in themes with safe customization
- Standalone applications with optional audio and branding

## Project boundary

ConversaUI owns presentation and browser interaction. Your backend owns intelligence
and data processing.

| ConversaUI | Your backend |
|---|---|
| Chat layout and input | Models and agent logic |
| Streaming display | Token generation |
| Audio recording and upload | Transcription |
| Bounded attachment selection and upload | Malware scanning and document parsing |
| Accessible audio playback | Speech generation |
| Conversation-history presentation | Authentication and persistence |

Read [ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[ACCESSIBILITY.md](docs/ACCESSIBILITY.md) before contributing.

See [ROADMAP.md](docs/ROADMAP.md) for planned post-1.0 work.


