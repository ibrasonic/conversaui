# Changelog

All notable changes to ConversaUI are documented here. The project follows
[Semantic Versioning](https://semver.org/).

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
