# Threat model

ConversaUI is a UI and transport layer. It assumes application handlers and
configuration are trusted, while browser requests and uploaded files are untrusted.

## Protected boundaries

- JSON request shapes, message roles, audio size, and audio MIME types are validated.
- Configured message-length limits are enforced by local text and attachment routes;
  the browser limit is not treated as a security boundary.
- Local attachment requests enforce body, count, per-file, and combined limits before
  invoking application code.
- Attachment MIME types are allowlisted and checked against file signatures; display
  filenames are stripped of path components and non-printable characters.
- Attachment bytes are not parsed, executed, extracted, or permanently stored by
  ConversaUI. Allowlisted images and videos may be rendered in the browser after
  signature validation.
- Backend text passes through a restricted Markdown renderer and DOM sanitizer.
  Active HTML, event attributes, and unsafe URL protocols are removed.
- Generic link previews are derived locally and do not fetch arbitrary sites.
  Privacy-enhanced YouTube frames load only after explicit user activation.
- Theme customization is restricted to named semantic tokens and rejects CSS
  delimiters.
- Local files are served only when explicitly configured by the developer.
- Generated audio assets use unguessable identifiers and a bounded registry.
- Generated file assets use unguessable identifiers, safe filenames, a bounded
  registry, `no-store`, `nosniff`, and attachment disposition for non-media content.
- Form schemas originate only from trusted Python objects. Model-generated HTML and
  arbitrary browser schemas are not accepted.
- Form submissions use bounded JSON bodies, exact field allowlists, server-side type
  and constraint validation, random expiring identifiers, and single-use replay
  protection.
- Submitted form values are passed only to the configured application callback and
  are excluded from visible messages and model conversation history.
- Connector configuration is restricted to bounded display metadata, trusted
  built-in icons, capabilities, and validated root-relative or HTTP(S) lifecycle
  URLs without embedded credentials or fragments.
- Connector status and disconnect responses accept only known public states.
  Lifecycle failures expose only customer-safe text, status failures are not treated
  as disconnection, and failed disconnects preserve the last known state.
- Connector navigation requires explicit user activation. ConversaUI does not
  perform OAuth, process callbacks, store credentials or connection state, invoke
  provider SDKs, or execute tools.
- Application errors are logged server-side with run context while browser responses
  receive only a configurable customer-safe message.

## Application responsibilities

Applications must provide authentication, authorization, rate limiting, CSRF and
origin policy where required, persistence security, malware scanning, model and tool
safety, secrets management, TLS termination, and deployment hardening.

Applications using form messages must additionally provide user ownership checks,
purpose and consent notices, secure persistence and delivery, field-level access
control, retention and deletion policies, and protection for downstream services.
ConversaUI forms are not suitable for passwords, payment-card details, API keys, or
other authentication secrets.

Applications using connectors must authenticate and authorize every lifecycle route,
enforce connector ownership, protect state changes against CSRF, validate OAuth
state and PKCE, request minimal provider scopes, encrypt and rotate tokens, revoke
provider access on disconnect, and avoid returning secrets in status or account
labels. Connecting an account does not authorize every agent action. Applications
must separately enforce tool permissions, confirmations, rate limits, audit records,
and prompt-injection defenses for connected-service data.

Applications that process or retain attachments must additionally provide parser sandboxing,
per-user quotas, storage isolation, retention and deletion policies, privacy notices,
prompt-injection defenses, and disclosure before transferring files to third parties.
File-signature validation identifies a format; it does not prove that a file is safe.

Remote voice and attachment endpoints must configure appropriate CORS,
authentication, request limits, and equivalent server-side validation. Browser
`accept` filters and MIME values are not security controls. ConversaUI does not
execute message text, uploaded files, model output, or tool calls.

Media previews can display malicious or disturbing visual content even when the file
format is valid. Applications must apply moderation appropriate to their users.
Applications are also responsible for captions, transcripts, and audio descriptions
for media content; the accessible player cannot manufacture missing alternatives.

ConversaUI's generated-file registry is process-local and temporary. Applications
must provide authenticated durable storage when files need to survive cache eviction,
server restart, page reload, or conversation closure.

## Reporting

Report vulnerabilities according to the root `SECURITY.md`. Do not include secrets or
private user data in reports.
