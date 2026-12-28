# Changelog

All notable changes to ConversaUI are documented here. The project follows
[Semantic Versioning](https://semver.org/).

## 1.7.7 — 2026-12-28

### Fixed

- Mobile screen-reader users can now focus and activate slash-command options
  without the command menu closing before the command is sent.

## 1.7.6 — 2026-12-28

### Fixed

- Touch-first devices now receive mobile guidance throughout the composer,
  command menu, interactive messages, controls, and media viewer instead of
  desktop-only keyboard instructions.

## 1.7.5 — 2026-12-28

### Fixed

- Voice-note sending now waits for the recording-stop cue to finish, preventing
  upload or response sounds from interrupting it.
- The packaged recording-stop cue begins immediately instead of including
  leading silence.

## 1.7.4 — 2026-12-28

### Fixed

- Microphone capture now waits for the recording-start cue to finish instead of
  starting when audio playback merely begins, preventing mobile audio-session
  ducking from lowering the cue.

## 1.7.3 — 2026-12-28

### Fixed

- Hold gestures now capture the active pointer so sliding outside the microphone
  still reaches the discard or lock action.
- Gesture click suppression now expires after each interaction instead of
  consuming a later intentional Start or Stop press.
- Recording cues now play outside the active microphone capture session so
  mobile browsers do not lower, reroute, or obscure them.

## 1.7.2 — 2026-12-28

### Fixed

- Voice recording is exposed as a regular button instead of a toggle/checkable
  control, matching its press-and-hold interaction.
- Touch gestures now unlock configured sounds before the hold timer runs, and
  consecutive interface sounds no longer overlap.
- The packaged recording-start cue begins immediately instead of including
  leading silence.

### Added

- Touch users can slide left while holding to discard a recording or slide up
  to lock it and access Pause, Resume, Discard, and Send controls.

## 1.7.1 — 2026-12-28

### Added

- Added touchscreen press-and-hold voice recording that starts after a short
  hold, sends on release, and cancels safely when the pointer gesture is
  interrupted.
- Added hidden assistive instructions for the hold-to-record interaction while
  retaining tap toggling and configured keyboard shortcuts.

### Changed

- Touch-first devices now move focus to the conversation after text and voice
  submissions so response completion does not reopen the software keyboard.
- Voice-note playback now pauses any previously playing voice note.
- The narrow-screen composer keeps attachment, microphone, and send controls
  beside the message field in a compact chat-style row.

## 1.7.0 — 2026-12-19

### Added

- Added immutable developer-defined `SlashCommand` configuration with bounded,
  validated command names and descriptions that respect the composer message limit.
- Added an accessible composer command list that opens for `/`, filters as the user
  types, supports Arrow, Home, End, Enter, and Escape, retains editor focus, and
  sends activated commands through the normal chat pipeline.

## 1.6.0 — 2026-12-19

### Added

- Added immutable developer-defined `SuggestedPrompt` configuration with bounded,
  unique labels and messages that must respect the configured message-length limit.
- Added responsive accessible suggested-prompt controls to the pristine empty state.
  Activating a suggestion sends it immediately through the normal chat pipeline and
  hides the suggestions without placing text in the composer.
- Added `show_sound_toggle` so applications can hide the visible sound control
  independently of configured sound playback.

### Changed

- Moved the visible attachment constraints below the composer controls and rewrote
  them as concise accepted-type and size guidance while preserving their
  screen-reader association with the attachment button.

## 1.5.0 — 2026-12-18

### Added

- Added immutable `Connector`, `ConnectorCapability`, and `Connectors` APIs with
  validated identifiers, bounded metadata, trusted built-in icons, unique
  capabilities, and safe lifecycle URLs.
- Added an optional header connector manager with a native connector combobox,
  textual states, masked account labels, capabilities, privacy notices, connected
  count, status retry, and connect, reconnect, manage, and disconnect actions.
- Added a separate accessible disconnect confirmation alert dialog with cancel-first
  focus, Escape handling, focus restoration, duplicate-request prevention, and
  customer-safe errors.
- Added generic status and disconnect response validation plus a deterministic local
  connector lifecycle example.

### Security

- Connector URLs reject unsupported protocols, protocol-relative paths, embedded
  credentials, and fragments, and navigation requires explicit user activation.
- Unknown or malformed lifecycle states are rejected. Status failures are never
  presented as disconnected, and failed disconnects preserve the last known
  connection state.
- Backend lifecycle error bodies are never rendered to visitors.
- OAuth, credentials, provider SDKs, connector ownership, CSRF protection, tool
  authorization, MCP, and agent-tool execution remain application responsibilities.

## 1.4.0 — 2026-12-18

### Added

- Added optional `MessageInput` character limits with a screen-reader description,
  over-limit announcement, optional visual counter, and matching server enforcement
  for text and attachment messages.
- Added immutable developer-defined `ChatForm`, `FormField`, `FormOption`,
  `FormSubmission`, and `FormSettings` APIs.
- Added accessible form messages with text, multiline text, email, telephone, number,
  date, native combobox/select, radio, consent-checkbox, and checkbox-group fields.
- Added configurable required, description, placeholder, text-length, numeric-range,
  date-range, option, submit-label, and success-message properties.
- Added inline client and server validation, first-error focus, preserved correction
  state, submission progress, responsive layouts, and accessible completion states.
- Added synchronous, asynchronous, generator, and async-generator form callbacks
  using the standard response stream.
- Added configurable customer-facing backend error messages while retaining detailed
  exceptions only in server logs with their run identifiers.

### Security

- Forms are trusted Python objects and never model-generated HTML or arbitrary
  browser schemas.
- Form submissions use random expiring single-use identifiers, bounded JSON bodies,
  exact field allowlists, type and range checks, and server-side replay protection.
- Validated form values are delivered only to the developer callback. They are not
  added to visible messages, model input, or conversation history.
- Password, payment, arbitrary HTML, script, and file-upload form fields are not
  supported.
- Chat, voice, attachment, form, generated-media, and history-loader failures no
  longer expose provider or internal exception details to visitors.

## 1.3.0 — 2026-12-18

### Added

- Added sanitized provider-Markdown rendering with safe clickable HTTP, HTTPS, and
  email links.
- Added local link cards and click-to-load privacy-enhanced YouTube previews.
- Added immutable `ChatFile` assistant responses with bounded temporary delivery,
  explicit downloads, and safe image/video previews.
- Added full-screen accessible image and video viewing with focus management,
  Escape-to-close, play/pause, seeking, and mute keyboard controls.
- Added configurable `RichContent` policies for Markdown, hyperlinks, link previews,
  YouTube previews, media previews, downloads, preview limits, and video seek steps.
- Added configurable per-file, registry-count, and aggregate in-memory limits for
  temporary assistant files.
- Added sent-file preview and download actions for the lifetime of the browser page.
- Added validated GIF, WebP, MP4, and WebM uploads.
- Added message-level Enter/Space activation for a single media preview or unique
  hyperlink, with immediate video-control focus and arrow-key seeking.
- Replaced browser-dependent native video interaction with an accessible custom
  player, modal background inertness, active focus containment, global viewer
  shortcuts, and explicit playback, seek, mute, and full-screen controls.
- Scoped ARIA application mode to the video player so screen readers can pass custom
  playback shortcuts without placing the entire chat in application mode.
- Added Up/Down Arrow volume control and Enter-based full-screen toggling to the
  application-mode video player.
- Replaced visible file-download links with responsive labelled buttons backed by a
  same-origin/blob-only URL policy and client-side filename sanitization.

### Security

- Rich text is sanitized with a restrictive element and attribute allowlist.
- Unsafe link protocols and raw active HTML are removed.
- Arbitrary websites are not fetched to build link previews.
- Temporary assistant files use safe display filenames, `nosniff`, and private
  `no-store` responses.
- YouTube content is not loaded until the user explicitly activates its preview.

## 1.2.0 — 2026-12-15

### Added

- Added `VoiceInput.autoplay_responses`, enabled by default, so applications can
  require manual assistant-audio playback when needed.
- Added `VoiceInput.show_transcripts`, disabled by default, for optional visible user
  and assistant voice-note transcripts.
- Added `VoiceNote.input_transcript` so recognized user speech can remain available
  to later backend history without appearing in the interface.

### Changed

- Assistant voice responses now attempt automatic playback while retaining native
  playback controls as a browser-policy fallback.
- Voice transcripts remain internal by default and are excluded from visible content
  and voice-message accessibility labels.

### Fixed

- Response completion no longer moves focus to the composer after the user has moved
  into the message list or another control.

## 1.1.0 — 2026-12-15

### Added

- Optional `AttachmentInput` and immutable `AttachmentUpload` APIs.
- Accessible `Alt+A` attachment picker, selected-file cards, removal controls,
  delivery states, responsive layout, and attachment-only messages.
- Local and remote multipart attachment handler contracts using the existing
  Server-Sent Event response stream.
- PNG, JPEG, PDF, and UTF-8 text allowlists with content-signature validation.
- Configurable file count, per-file size, combined size, and bounded request limits.

### Security

- Uploaded filenames are reduced to safe display names and are never used as paths.
- Uploaded contents are not parsed, rendered, executed, extracted, or permanently
  stored by ConversaUI.
- Unsupported, empty, oversized, malformed, and type-mismatched files are rejected
  before application handlers run.

## 1.0.2 — 2026-12-15

### Fixed

- Removed composer help and internal operational status from screen-reader browse
  navigation while preserving the editor's accessible description.
- Cleared message live-region content after it is announced so completed messages
  do not remain as duplicate content after the composer.

## 1.0.1 — 2026-12-15

### Fixed

- Made keyboard shortcuts reliable when modifiers or keyboard layouts change
  `KeyboardEvent.key` by also matching the physical key code.
- Ignored repeated global shortcut events so holding a shortcut cannot trigger
  an action more than once.
- Captured global shortcuts before focused child controls can consume them.

## 1.0.0 — 2026-12-15

First stable release.

### Added

- Accessible text chat with sync, async, generator, and async-generator handlers
- Versioned Server-Sent Event streaming protocol
- User and assistant voice-note messages
- Backend-generated audio responses
- Optional backend conversation-history combobox
- Six built-in themes and semantic theme customization
- Default and configurable sound effects
- Keyboard navigation, configurable shortcuts, and natural-language shortcut descriptions
- Default-on message copy controls
- Responsive, reduced-motion, forced-colors, and screen-reader behavior
- Automatic default-browser opening after local server readiness

### Stability

- Public Python APIs and protocol version 1.0 follow the compatibility policy
- Python, TypeScript, browser, packaging, focus, and automated accessibility checks
