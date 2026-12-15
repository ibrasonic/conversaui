# Architecture

ConversaUI is a presentation layer. It does not implement models, RAG, tools,
authentication, persistence, guardrails, observability, speech recognition, or
speech generation.

## Packages

- `src/conversaui`: Python API, ASGI application, event normalization, and protocol.
- `frontend`: Svelte application compiled into the Python wheel.
- `examples`: minimal examples that double as documentation smoke tests.
- `tests`: protocol, server, browser, and accessibility tests.

## Boundaries

Backends connect through normal callables or the public event protocol. ConversaUI
does not import or depend on agent frameworks. Framework-specific code belongs in
the application that uses ConversaUI.

Authentication and persistence remain backend responsibilities. The frontend only
displays the user and conversation information returned by the backend. Sharing
providers are transport adapters so the core project does not operate tunnel
infrastructure.

## Transport

The browser posts a message and history to `/api/chat`. The server responds with
Server-Sent Events. Events contain a protocol version and map toward AG-UI concepts.
WebSocket support is reserved for bidirectional audio and other live inputs.

## Attachment boundary

Attachments use a separate opt-in multipart endpoint and handler. ConversaUI:

1. Enforces a bounded request body, file count, per-file size, and combined size.
2. Allows only configured content-validated PNG, JPEG, PDF, and UTF-8 text files.
3. Removes path components and control characters from display filenames.
4. Keeps uploaded content in memory only for the duration of the handler call.
5. Displays metadata cards but never renders or parses uploaded file contents.
6. Returns the same text and voice-note event stream as other inputs.

The application owns authentication, authorization, malware scanning, parsing,
storage, retention, privacy, prompt-injection defenses, and any transfer to models
or third-party services. Remote attachment endpoints must implement the same
validation independently.

## Voice boundary

The browser may record audio and send the recording to a backend endpoint. The
backend chooses whether and how to transcribe it. ConversaUI only:

1. Requests microphone permission after a user action.
2. Shows accessible recording, stopped, uploading, and error states.
3. Sends the recorded audio and metadata to the backend.
4. Displays the text, audio, or error events returned by the backend.
5. Provides accessible playback controls for returned audio.
6. Preserves backend-provided user and assistant transcripts in conversation history.

Assistant audio attempts automatic playback by default; applications can disable it
with `VoiceInput(autoplay_responses=False)`. User and assistant transcripts remain
hidden from the interface and accessibility labels by default while still being sent
in later backend history. Applications opt into visible transcripts with
`VoiceInput(show_transcripts=True)`.

ConversaUI never selects, downloads, hosts, or runs a transcription or text-to-speech
model.

## Focus management

Submitting a message normally leaves focus in the composer. ConversaUI records the
focused element when a request starts and returns focus to the composer only when the
user has not moved elsewhere. A completed response therefore cannot steal focus from
the keyboard-navigable message list, history selector, or another control.

## Frontend

The frontend uses Svelte and design tokens. Native HTML is preferred. Bits UI is
the approved source for complex accessible primitives such as dialogs, menus, and
popovers. Components must not hand-roll established ARIA patterns.

