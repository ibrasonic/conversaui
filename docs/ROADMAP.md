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
- Citations, rich document previews, generated file downloads, and code artifacts
- Suggested prompts, feedback, retry, edit, and conversation branching
- AG-UI conformance and published protocol JSON Schema
- WebSocket and bidirectional live-audio connectors
- FastAPI mounting helpers
- Optional public-sharing tunnel adapters
- Embeddable web component and floating widget
- Internationalization and right-to-left layouts

## Planned connector management

Connector management will be an optional presentation and transport feature for
applications that integrate services such as Gmail, Google Calendar, Drive, Slack,
or Notion. ConversaUI will show and manage connection state without becoming an
OAuth provider, credential vault, or agent-tool runtime.

### Proposed Python API

Applications will register provider metadata and explicit lifecycle callables:

```python
ui.Chat(
    reply,
    connectors=ui.Connectors(
        identify_user=identify_user,
        providers=[
            ui.Connector(
                id="gmail",
                name="Gmail",
                description="Read email and create drafts.",
                icon="mail",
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
                status=get_gmail_status,
                connect=connect_gmail,
                callback=complete_gmail_connection,
                disconnect=disconnect_gmail,
            ),
        ],
    ),
)
```

`status`, `connect`, `callback`, and `disconnect` manage only the account connection.
Operational functions such as `gmail.search_email()` and `gmail.create_draft()`
remain normal tools registered with the developer's agent backend. Connecting an
account never grants the model direct access to credentials or permission to perform
every supported action.

Local lifecycle handlers and a remote connector endpoint will be mutually exclusive,
matching the existing local-handler/remote-endpoint pattern. All handlers will use one
typed connector context containing the connector identifier, authenticated application
user, generated callback URL, and safe request metadata.

### User experience

- Connectors are hidden unless the application configures at least one provider.
- A familiar settings-style interface lists available, connected, disconnected,
  reconnect-required, loading, and error states.
- Each provider explains its purpose, requested capabilities, and actions that require
  confirmation before authorization begins.
- Connect, reconnect, manage, and disconnect controls are fully keyboard accessible.
- OAuth navigation requires an explicit user action.
- Status changes use concise polite announcements, and dialogs restore focus to the
  control that opened them.
- Account labels are optional and may be masked by the backend.

### Security boundary

ConversaUI will never receive, persist, return, log, or expose provider passwords,
OAuth client secrets, access tokens, refresh tokens, browser cookies, or API keys.
Applications remain responsible for:

- Authentication and connector ownership
- OAuth state, PKCE, callback validation, and minimal scopes
- Encrypted credential storage, refresh, rotation, and revocation
- CSRF and origin protection for state-changing requests
- Provider privacy requirements and terms of service
- Tool authorization, rate limits, audit records, and confirmation policies
- Prompt-injection defenses for data returned by connected services

Connection authorization and action approval remain separate. For example, connecting
Gmail may allow a backend tool to create a draft, but sending that draft can still
require a specific user confirmation.

### Delivery plan

1. Define immutable connector, capability, context, status, redirect, and error types.
2. Add validated local-handler and remote-endpoint configuration contracts.
3. Add status, connect, callback, and disconnect routes with explicit failure events.
4. Build the accessible connector-management interface and responsive states.
5. Add Python, protocol, browser, focus, keyboard, and axe regression tests.
6. Publish a reference Gmail example that keeps OAuth and agent tools outside the
   ConversaUI package.
7. Integrate confirmation-required capabilities with the future structured tool-call
   and approval-request protocol.

Dynamic plugin execution, password collection, browser-cookie import, a connector
marketplace, and credential storage are explicitly outside the initial scope.

Roadmap items are accepted only when they preserve the UI-only boundary and meet the
project's accessibility requirements.
