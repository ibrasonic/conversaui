# Roadmap

## 1.0 — Stable core

- Stable callable and versioned SSE contracts
- Sync, async, generator, and async-generator handlers
- Text streaming and two-way voice-note messages
- Optional backend-provided conversation history
- Six responsive themes and safe semantic-token customization
- Default and configurable sounds, branding, labels, and shortcuts
- Keyboard navigation and message-only screen-reader announcements
- Python, frontend, packaging, browser, focus, reduced-motion, and axe tests
- Semantic-versioning compatibility policy and automated tagged builds

## Post-1.0

The following features are not part of the 1.0 compatibility promise:

- Structured tool calls, results, errors, and approval requests
- Citations, rich document previews, and code artifacts
- Feedback, retry, edit, and conversation branching
- AG-UI conformance and published protocol JSON Schema
- WebSocket and bidirectional live-audio connectors
- FastAPI mounting helpers
- Optional public-sharing tunnel adapters
- Embeddable web component and floating widget
- Internationalization and right-to-left layouts

## 1.7 — Discoverable slash commands

- Trusted immutable Python configuration with validated commands and descriptions
- Case-insensitive composer filtering without a separate execution protocol
- Accessible listbox semantics, result announcements, and retained editor focus
- Arrow, Home, End, Enter, Escape, pointer, and touch operation
- Standard message validation, history, sounds, errors, and backend allowances

## 1.4 — Bounded input and structured forms

- Configurable composer character limits with browser and server enforcement
- Trusted Python-defined form messages selected by application or agent routing
- Accessible field validation, correction, progress, and completion states
- Expiring single-use submissions delivered privately to developer callbacks
- No model-generated schemas and no submitted values in model conversation history

## 1.5 — Connector management

Connector management is an optional presentation and transport feature for
applications that integrate services such as Gmail, Google Calendar, Drive, Slack,
or Notion. ConversaUI shows and manages connection state without becoming an
OAuth provider, credential vault, or agent-tool runtime.

### Python API

Applications will register trusted display metadata and backend URLs:

```python
ui.Chat(
    reply,
    connectors=ui.Connectors(
        providers=[
            ui.Connector(
                id="gmail",
                name="Gmail",
                description="Read email and create drafts.",
                icon="mail",
                status_endpoint="/connectors/gmail/status",
                connect_url="/connectors/gmail/connect",
                manage_url="/connectors/gmail/manage",
                disconnect_endpoint="/connectors/gmail/disconnect",
                capabilities=[
                    ui.ConnectorCapability(
                        id="search_email",
                        name="Search email",
                    ),
                    ui.ConnectorCapability(
                        id="send_email",
                        name="Send email",
                        requires_confirmation=True,
                    ),
                ],
            ),
        ],
    ),
)
```

ConversaUI requests safe status data and invokes developer-provided connection
URLs. It does not call provider SDKs, perform OAuth exchanges, process callbacks,
identify users, or store connection state.

Operational functions such as `gmail.search_email()` and `gmail.create_draft()`, or
equivalent MCP tools, remain entirely within the developer's agent backend. Connecting
an account never grants the model direct access to credentials or permission to
perform every supported action.

### User experience

- Connectors are hidden unless the application configures at least one provider.
- A `+ Add connectors` button appears in the application header action group beside
  the theme and sound controls. Connectors are an application-level setting and do
  not belong in the message composer.
- The button opens a modal dialog titled `Connectors`. The dialog contains an
  `Available connectors` combobox followed by one focused connector-detail panel.
- Selecting a connector shows its trusted icon, name, description, connection state,
  optional masked account label, capabilities, confirmation-required actions, and
  privacy explanation.
- The primary action changes with state: `Connect`, `Reconnect`, or `Manage`.
  A connected connector also exposes a visually distinct `Disconnect` action.
- Disconnect opens a separate destructive-action confirmation pop-up. The connector
  dialog remains visually behind it but becomes inert while the confirmation is
  active, so only one modal and focus trap is interactive at a time.
- The trigger may show a small connected-count badge while retaining the visible
  `+ Add connectors` label.
- The interface represents available, connected, disconnected, reconnect-required,
  loading, disconnecting, and error states without relying on color alone.
- Connect, reconnect, manage, and disconnect controls are fully keyboard accessible.
- OAuth navigation requires an explicit user action.
- Status changes use concise polite announcements, and dialogs restore focus to the
  control that opened them.
- Account labels are optional and may be masked by the backend.

### Interaction layout

Desktop:

```text
┌─────────────────────────────────────────────────────────────────────┐
│ Brand                  [+ Add connectors] [Theme] [Sounds]          │
└─────────────────────────────────────────────────────────────────────┘

                 ┌──────────────────────────────────────┐
                 │ Connectors                       [×] │
                 │                                      │
                 │ Available connectors                 │
                 │ [ Gmail                          ▾ ] │
                 │                                      │
                 │ [icon] Gmail                         │
                 │ Read email and create drafts.        │
                 │                                      │
                 │ Status: Not connected                │
                 │ Capabilities                         │
                 │ • Search email                       │
                 │ • Send email — confirmation required │
                 │                                      │
                 │                         [Connect]     │
                 └──────────────────────────────────────┘
```

On narrow screens the header actions wrap cleanly, and the dialog becomes a
near-full-width sheet with comfortable touch targets. It must not overflow the
viewport, hide the close control, or place the action buttons off-screen.

Disconnect confirmation:

```text
                 ┌──────────────────────────────────────┐
                 │ Disconnect Gmail?                [×] │
                 │                                      │
                 │ The agent will no longer be able to  │
                 │ use Gmail until you connect it again.│
                 │                                      │
                 │             [Cancel] [Disconnect]    │
                 └──────────────────────────────────────┘
```

### Dialog behavior

- Opening the dialog moves focus to its heading or connector combobox.
- The combobox uses the platform-native select interaction in the first release. This
  provides familiar keyboard, touch, zoom, and screen-reader behavior without a
  fragile custom autocomplete implementation.
- Changing the selection updates the detail panel and status request.
- Activating `Disconnect` opens a separate modal `alertdialog` with a clear title,
  consequence, `Cancel`, and destructive `Disconnect` button.
- While the confirmation is open, the connector dialog is inert and excluded from
  keyboard and screen-reader interaction.
- `Escape`, the close button, or `Cancel` closes the confirmation and restores focus
  to the connector dialog's `Disconnect` button.
- Confirming starts the disconnect request, prevents duplicate submission, then
  returns to the selected connector detail with its updated status.
- Closing returns focus to `+ Add connectors`.
- `Tab` and `Shift+Tab` remain within the modal while it is open.
- Loading preserves the selected connector and disables only actions that cannot run.
- A failed status request displays `Status unavailable` with `Try again`; it never
  presents the connector as disconnected.
- Connect and manage navigation occur only after a user activates their buttons.
- Successful disconnect announces the new status. A failed request returns to the
  confirmation pop-up with an actionable error and keeps the connection state intact.

### Visual design

- Reuse ConversaUI theme tokens, typography, spacing, focus rings, radii, shadows,
  reduced-motion behavior, and high-contrast mode.
- Use a restrained surface hierarchy: dialog, selection control, then detail panel.
- Use one clear primary action. Disconnect is a danger action but must remain legible
  and reachable without competing visually with Connect or Manage.
- Use trusted built-in icons rather than remote SVG or HTML supplied by applications.
- Keep descriptions concise and avoid decorative animation.
- Meet WCAG target sizes and contrast; state meaning must include text and semantics,
  not only icons or color.

### Security boundary

ConversaUI will never receive, persist, return, log, or expose provider passwords,
OAuth client secrets, access tokens, refresh tokens, browser cookies, or API keys.
Applications remain responsible for:

- Authentication and connector ownership
- Connector status and lifecycle endpoints
- OAuth redirects, state, PKCE, callback validation, and minimal scopes
- Encrypted credential storage, refresh, rotation, and revocation
- CSRF and origin protection for state-changing requests
- Provider privacy requirements and terms of service
- Tool authorization, rate limits, audit records, and confirmation policies
- Prompt-injection defenses for data returned by connected services

Connection authorization and action approval remain separate. For example, connecting
Gmail may allow a backend tool to create a draft, but sending that draft can still
require a specific user confirmation.

### Delivered scope

- Immutable connector, capability, and status contracts
- Validated identifiers, URLs, metadata, built-in icons, and capabilities
- Accessible responsive manager, lifecycle states, retry, and disconnect confirmation
- Python, protocol, browser, focus, keyboard, and axe regression tests
- Deterministic reference endpoints that require no OAuth, credentials, providers,
  or agent tools

Confirmation-required capability labels are present now. Integrating them with a
future structured tool-call and approval-request UI remains a separate roadmap item.

Dynamic plugin execution, password collection, browser-cookie import, a connector
marketplace, credential storage, OAuth implementation, provider SDKs, MCP clients,
and agent-tool execution are explicitly outside the initial scope.

Roadmap items are accepted only when they preserve the UI-only boundary and meet the
project's accessibility requirements.

## 1.6 — Suggested prompts and UI flexibility

- Trusted immutable Python configuration with separate visible labels and messages
- Immediate explicit sending through the standard chat pipeline
- Empty-state-only presentation that does not overwrite drafts or attachments
- Matching message limits, server validation, sounds, focus, errors, and history
- Responsive keyboard and screen-reader-accessible controls
- Independent visibility control for the sound toggle
- Clear attachment guidance positioned beneath the complete composer controls
