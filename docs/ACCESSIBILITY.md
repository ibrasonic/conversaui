# Accessibility standard

ConversaUI targets WCAG 2.2 Level AA for built-in components. This is not a
guarantee that applications remain conformant after custom content or styling.

## Non-negotiable behavior

- The message composer keeps focus after submission unless the user intentionally
  moves focus while waiting; response completion never steals focus from the message
  list or another control.
- The composer is never disabled merely to prevent duplicate submission.
- Streaming tokens are not announced individually.
- A dedicated polite live region announces only submitted user messages and
  completed assistant responses.
- The named conversation log remains navigable with live updates disabled so
  message controls and author headings are not repeated automatically.
- Current messages use roving focus: Alt+2 enters the list; Up/Down, Home, and
  End navigate; Enter or Space operates a focused voice note.
- Optional backend conversation history uses a native labeled combobox: Alt+1
  focuses it, selecting an option replaces the message list, and Enter returns
  focus to the editor.
- Alt+E always returns focus to the message editor.
- All controls have visible text or accessible names.
- Keyboard behavior follows WAI-ARIA Authoring Practices.
- Themes meet text and non-text contrast requirements.
- Motion respects `prefers-reduced-motion`.
- Voice notes always expose native playback controls. Transcripts are retained for
  backend history but hidden by default; applications that require a visual text
  alternative must enable `VoiceInput(show_transcripts=True)`.
- Assistant voice replies attempt automatic playback by default and retain native
  controls when browser policy blocks it. Applications can set
  `VoiceInput(autoplay_responses=False)` to require manual playback.
- Voice recording exposes named start and stop controls and recording duration.
- Optional attachments expose a named `Alt+A` picker, visible type and size
  metadata, individually named removal controls, and text delivery states.
- Uploaded file contents are never used as the only accessible name or rendered as
  active document previews.
- Copy controls are keyboard accessible and preserve composer focus.
- Failures use visible alert semantics rather than mixing operational updates into
  message announcements.
- Mobile controls target at least 44 by 44 CSS pixels where practical.

## Required testing

- Svelte compiler accessibility diagnostics
- Role- and label-based component tests
- Playwright keyboard and focus tests
- axe-core scans for every significant UI state and built-in theme
- Manual NVDA, VoiceOver, TalkBack, zoom, high-contrast, and voice-control checks

