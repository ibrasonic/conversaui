# Changelog

All notable changes to ConversaUI are documented here. The project follows
[Semantic Versioning](https://semver.org/).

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
