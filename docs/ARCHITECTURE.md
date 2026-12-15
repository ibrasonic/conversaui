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

## Voice boundary

The browser may record audio and send the recording to a backend endpoint. The
backend chooses whether and how to transcribe it. ConversaUI only:

1. Requests microphone permission after a user action.
2. Shows accessible recording, stopped, uploading, and error states.
3. Sends the recorded audio and metadata to the backend.
4. Displays the text, audio, or error events returned by the backend.
5. Provides accessible playback controls for returned audio.

ConversaUI never selects, downloads, hosts, or runs a transcription or text-to-speech
model.

## Frontend

The frontend uses Svelte and design tokens. Native HTML is preferred. Bits UI is
the approved source for complex accessible primitives such as dialogs, menus, and
popovers. Components must not hand-roll established ARIA patterns.

