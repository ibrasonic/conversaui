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

## Message length limits

Applications can prevent oversized text prompts with `MessageInput`:

```python
ui.Chat(
    reply,
    message_input=ui.MessageInput(
        max_length=1_000,
        show_character_count=False,
    ),
).launch()
```

The browser stops accepting characters at the configured limit, includes the maximum
in the message box's screen-reader description, announces an attempt to exceed it,
and the local text and attachment endpoints enforce the same limit again. The counter
is visually hidden by default. Set `show_character_count=True` only when the
application should also display a visual counter. Client enforcement is a usability
feature; server enforcement is authoritative.

This is a character limit, not a model-token counter. Tokenization differs by model
and provider. Applications that require an exact token budget must enforce it in
their backend with the tokenizer for the selected model. A character limit still
reduces accidental prompt size and unnecessary token use.

## Suggested prompts

Applications can help users begin a conversation with trusted developer-defined
suggestions:

```python
ui.Chat(
    reply,
    suggested_prompts=[
        ui.SuggestedPrompt(
            "Explore available courses",
            "What courses are currently available?",
        ),
        ui.SuggestedPrompt(
            "Choose a learning path",
            "Help me choose a learning path based on my experience.",
        ),
    ],
).launch()
```

The visible label and exact message are both shown so users know what will be sent.
Activating a suggestion sends its message immediately through the same chat pipeline
as a manually entered message; it does not place text in the composer for review.
Suggestions appear only while the conversation is empty and the composer has no
draft or selected attachments. They disappear as soon as a message is sent.

ConversaUI supports at most eight unique suggestions. Labels can contain up to 100
characters, prompts can contain up to 2,000 characters, and every prompt must also
fit the configured `MessageInput.max_length`.
Suggested messages receive the same server validation, history handling, sounds,
focus behavior, error handling, and duplicate-request protection as typed messages.
Applications that impose account allowances must enforce them in the backend for
both suggested and manually entered messages.

## Slash commands

Applications can expose trusted commands without requiring users to know or remember
them:

```python
ui.Chat(
    reply,
    slash_commands=[
        ui.SlashCommand(
            "/register",
            "Open the course registration form",
        ),
        ui.SlashCommand(
            "/contact",
            "Contact the team",
        ),
    ],
).launch()
```

Typing `/` in the composer opens the available command list. Additional characters
filter it case-insensitively. Up and Down Arrow move through results, Home and End
move to the first and last result, Escape closes the list without clearing the
draft, and Enter sends the selected command immediately through the standard chat
pipeline. Pointer and touch activation send the same exact command. The composer
retains focus while the list is operated.

Commands must start with `/` followed by a lowercase letter and may contain lowercase
letters, numbers, hyphens, and underscores. ConversaUI supports at most 20 unique
commands. Commands can contain up to 50 characters, descriptions up to 200
characters, and every command must fit `MessageInput.max_length`.

Slash commands are discoverable messages, not a separate execution or authorization
system. The configured command is delivered to the application handler exactly like
typed text. Applications must still authenticate users, authorize sensitive actions,
validate state, and enforce account allowances in the backend. Deterministic commands
such as `/courses`, `/register`, or `/contact` can be routed before an AI provider so
they do not consume model tokens.

## Secure form messages

Handlers can return a trusted developer-defined form as a normal assistant message.
The model never creates HTML or a form schema. Your backend decides when to return
one of the forms you defined in Python:

```python
import conversaui as ui

def register(submission: ui.FormSubmission) -> str:
    course_service.register(
        full_name=submission.values["full_name"],
        email=submission.values["email"],
        experience=submission.values["experience"],
    )
    return "Your course registration was received."

registration_form = ui.ChatForm(
    "course_registration",
    "Register for the course",
    [
        ui.FormField(
            "full_name",
            "Full name",
            required=True,
            min_length=2,
            max_length=80,
        ),
        ui.FormField(
            "email",
            "Email address",
            type="email",
            required=True,
        ),
        ui.FormField(
            "experience",
            "Experience level",
            type="combobox",
            required=True,
            options=[
                ui.FormOption("beginner", "Beginner"),
                ui.FormOption("intermediate", "Intermediate"),
                ui.FormOption("advanced", "Advanced"),
            ],
        ),
        ui.FormField(
            "goals",
            "What would you like to learn?",
            type="textarea",
            min_length=10,
            max_length=500,
        ),
        ui.FormField(
            "consent",
            "I agree to be contacted about this course",
            type="checkbox",
            required=True,
        ),
    ],
    register,
    description=(
        "Complete the fields below. Your answers go directly to the "
        "registration service, not to the AI."
    ),
    submit_label="Send registration",
    success_message="Registration sent.",
)

def reply(message, history):
    decision = my_agent.route(message, history)
    if decision == "course_registration":
        return registration_form
    return my_agent.answer(message, history)

ui.Chat(reply).launch()
```

The same pattern can show a contact form when the user asks to message the developer
or when the backend decides that approved knowledge does not contain an answer. The
agent may select a known form name through application-owned routing or a trusted
tool, but ConversaUI accepts only the preconstructed `ChatForm` object returned by
the handler.

Supported field types are `text`, `textarea`, `email`, `tel`, `number`, `date`,
`combobox`, `select`, `radio`, `checkbox`, and `checkbox_group`. Use `combobox` for a
single choice from developer-defined options. It renders as the platform-native
select control, providing familiar keyboard, touch, zoom, and screen-reader behavior.
`select` remains an equivalent spelling. Text fields support minimum and maximum
lengths, number fields support minimum and maximum values, and date fields support
minimum and maximum ISO dates. Comboboxes, selects, radio groups, and checkbox groups
accept explicit `FormOption` values.

Each displayed form receives a random server-side identifier. Local submissions:

- expire after 30 minutes by default
- can be submitted only once
- reject missing, unknown, incorrectly typed, invalid, or out-of-range fields
- retain valid browser values while invalid fields are corrected
- focus and describe the first invalid field
- send validated values only to the form callback
- never add submitted values to visible chat, model context, or conversation history

Configure registry and request limits with:

```python
ui.Chat(
    reply,
    form_settings=ui.FormSettings(
        max_active_forms=100,
        expires_after_seconds=30 * 60,
        max_submission_bytes=64 * 1024,
    ),
).launch()
```

Form callbacks may be synchronous, asynchronous, generators, or async generators and
can return the same response parts as chat handlers. Password, payment, arbitrary
HTML, script, and file-upload fields are intentionally unsupported. Applications
remain responsible for authentication, authorization, CSRF/origin policy,
rate-limiting, consent records, persistence, encryption, retention, deletion, and
email or course-registration delivery.

## Connector management

Applications can add an accessible connector manager for services owned by their
backend:

```python
ui.Chat(
    reply,
    connectors=ui.Connectors(
        [
            ui.Connector(
                "gmail",
                "Gmail",
                "Search email and create drafts.",
                icon="mail",
                status_endpoint="/connectors/gmail/status",
                connect_url="/connectors/gmail/connect",
                manage_url="/connectors/gmail/manage",
                disconnect_endpoint="/connectors/gmail/disconnect",
                capabilities=[
                    ui.ConnectorCapability("search_email", "Search email"),
                    ui.ConnectorCapability(
                        "send_email",
                        "Send email",
                        requires_confirmation=True,
                    ),
                ],
            )
        ]
    ),
).launch()
```

The header button is hidden when connectors are not configured. When enabled, it
opens a modal manager with a native connector combobox, textual connection states,
optional backend-masked account labels, capability and confirmation notices, and
keyboard-accessible connect, reconnect, manage, retry, and disconnect actions.
Disconnect uses a separate confirmation alert dialog.

The application owns every lifecycle endpoint. A status endpoint returns:

```json
{
  "state": "connected",
  "accountLabel": "i***@example.com"
}
```

`state` must be `available`, `connected`, `disconnected`, or
`reconnect_required`. `accountLabel` is optional and should already be masked. A
disconnect endpoint accepts `POST` with an empty JSON object and must explicitly
confirm completion:

```json
{
  "state": "disconnected"
}
```

Status failures are shown as `Status unavailable`, never as disconnected. Lifecycle
error bodies are not displayed to visitors. Connector URLs must be root-relative or
absolute HTTP(S) URLs without credentials or fragments; navigation occurs only after
the user activates an action.

ConversaUI does not perform OAuth, process callbacks, store credentials or tokens,
identify users, call provider SDKs, expose agent tools, or implement MCP. Applications
must authenticate and authorize lifecycle routes, enforce connector ownership and
CSRF/origin policy, validate OAuth state and PKCE, request minimal scopes, encrypt and
revoke credentials, and separately authorize each agent tool action. Connecting an
account is not approval for every action.

See [`examples/basic.py`](examples/basic.py) for deterministic local endpoints that
demonstrate the contract without real accounts or credentials.

## Customer-safe backend errors

Provider, agent, voice, attachment, form, generated-media, and conversation-loader
exceptions are logged on the server but their details are not sent to visitors.
ConversaUI displays a calm generic message by default:

> We couldn't complete your request right now. The issue has been recorded for the
> team. Please try again soon.

Customize the title and message for your product or language:

```python
ui.Chat(
    reply,
    labels=ui.Labels(
        error_title="We couldn't complete that request.",
        backend_error=(
            "The issue has been recorded for our team. "
            "Please try again in a few minutes."
        ),
    ),
).launch()
```

Detailed exceptions remain available to application operators through server logs.
ConversaUI does not provide an alerting service by itself, so production deployments
should send error logs to the team's approved monitoring system. Never place API
keys, tokens, passwords, private form values, or unnecessary personal data in
exception messages.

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

The visible sound toggle is enabled by default whenever sounds are configured. Hide
it without disabling sound playback with:

```python
ui.Chat(
    reply,
    show_sound_toggle=False,
).launch()
```

Applications that hide this control while retaining sounds are responsible for
providing another discoverable way to disable non-essential audio when their
accessibility requirements call for one. Pass `sounds={}` to disable both sound
playback and the toggle.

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

On touchscreens, holding the microphone records and releasing sends. Sliding left
while holding discards the recording. Sliding up locks recording and reveals
Pause, Resume, Discard, and Send controls. A short tap and the configured keyboard
shortcut retain the start/stop interaction for keyboard and desktop users.

Assistant audio uses native playback controls and starts automatically by default.
Set `autoplay_responses=False` when users should press Play themselves.

Voice transcripts remain available to backend conversation history but are not shown
in the interface by default. Set `show_transcripts=True` only when both user and
assistant voice-note transcripts should be visible.

Response completion preserves the user's current focus. The composer keeps focus when
the user remains there, but ConversaUI does not move focus back from the message list
or another control. On touch-first devices, sending a message moves focus to the
conversation instead, preventing the software keyboard from reopening when the
response completes.

The voice button supports both interaction styles. A tap toggles recording, while a
touchscreen press-and-hold starts recording after a short hold and sends the voice
note when released. Canceling the pointer gesture cancels the recording. Keyboard
users retain the configured recording shortcut. On narrow screens, attachment,
voice, and send controls remain beside the message field in a compact chat-style
composer. Starting any voice note pauses every other playing voice note, so audio
messages never overlap.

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
`size` values. Local attachment endpoints enforce the configured file count, per-file size, combined
size, MIME allowlist, safe display filenames, and content signatures. The built-in
validated types are PNG, JPEG, GIF, WebP, MP4, WebM, PDF, and UTF-8 plain text.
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

## Rich text, links, and previews

Text messages render provider Markdown as clean semantic content. Headings, emphasis,
lists, quotes, tables, links, and code no longer expose their Markdown punctuation.
Raw HTML is sanitized, unsafe URL protocols are removed, and external links open with
`noopener noreferrer`.

Plain HTTP and HTTPS URLs are clickable. ConversaUI creates local link cards without
fetching arbitrary websites. YouTube links offer a privacy-aware preview that loads
`youtube-nocookie.com` only after the user activates **Load video**.

Configure these behaviors with `RichContent`:

```python
ui.Chat(
    reply,
    rich_content=ui.RichContent(
        markdown=True,
        hyperlinks=True,
        link_previews=True,
        youtube_previews=True,
        media_previews=True,
        downloads=True,
        max_link_previews=3,
        video_seek_seconds=5,
        max_temporary_files=100,
        max_temporary_file_size=25 * 1024 * 1024,
        max_temporary_file_bytes=100 * 1024 * 1024,
    ),
).launch()
```

All options are enabled by default. Set `youtube_previews=False` to keep YouTube links
as ordinary link cards, or `link_previews=False` to render only inline hyperlinks.

## Temporary sent and received files

Sent images and videos remain available for preview and download while the current
page is open. They use browser object URLs and are never uploaded to a ConversaUI
storage service. Reloading or closing the page invalidates them unless the application
implements its own conversation storage.

Handlers can return a temporary assistant file:

```python
def reply(message, history):
    report = create_report_bytes(message)
    return ui.ChatFile(
        report,
        filename="report.pdf",
        content_type="application/pdf",
        label="Generated report",
    )
```

`ChatFile` accepts bytes or an existing local path. Byte content is held in a bounded
in-memory cache and served with `Cache-Control: private, no-store`. Local paths are
served directly and are not copied. The file card includes a download action. Safe
image and video types also include a full-screen preview.

Download actions are real buttons rather than visible hyperlinks. The browser helper
accepts only current-page `blob:` URLs or same-origin HTTP(S) URLs, sanitizes the
download filename again, and rejects external, `data:`, and `javascript:` URLs.

`max_temporary_files`, `max_temporary_file_size`, and
`max_temporary_file_bytes` bound assistant-file delivery. The aggregate byte limit
counts in-memory byte sources; local paths do not consume the byte cache.

The media viewer:

- opens with Enter or Space when its message contains one previewable media file
- restores focus to the control that opened it
- closes with Escape
- uses a modal dialog that makes the background chat inert
- actively restores focus if it attempts to leave the viewer
- scopes ARIA application mode to the custom video player so screen readers pass its
  shortcut keys without requiring the user to enter focus mode manually
- provides labelled Play/Pause, rewind, forward, seek, mute, full-screen, download,
  and close controls
- uses Space for play/pause, Left/Right Arrow for seeking, Up/Down Arrow for
  volume, M for mute, Enter to toggle full screen, and Escape to close
- adapts to mobile, reduced motion, high contrast, and custom themes

Applications remain responsible for producing captions, transcripts, or audio
descriptions for media that requires them. ConversaUI provides an accessible player
but cannot generate missing accessibility content.

Assistant file responses are temporary presentation objects, not durable storage.
Use application-managed storage and authenticated URLs when files must remain
available after server restart, cache eviction, page reload, or conversation closure.

When keyboard focus is on a message containing exactly one unique hyperlink, Enter or
Space opens that link. Messages with several different links do not choose one
arbitrarily; users can Tab to the required link and activate it normally.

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


