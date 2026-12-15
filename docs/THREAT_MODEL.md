# Threat model

ConversaUI is a UI and transport layer. It assumes application handlers and
configuration are trusted, while browser requests and uploaded files are untrusted.

## Protected boundaries

- JSON request shapes, message roles, audio size, and audio MIME types are validated.
- Svelte text bindings escape backend-provided text.
- Theme customization is restricted to named semantic tokens and rejects CSS
  delimiters.
- Local files are served only when explicitly configured by the developer.
- Generated audio assets use unguessable identifiers and a bounded registry.
- Errors are surfaced explicitly and logged server-side.

## Application responsibilities

Applications must provide authentication, authorization, rate limiting, CSRF and
origin policy where required, persistence security, malware scanning, model and tool
safety, secrets management, TLS termination, and deployment hardening.

Remote voice endpoints must configure appropriate CORS and authentication policies.
ConversaUI does not execute message text, uploaded audio, model output, or tool calls.

## Reporting

Report vulnerabilities according to the root `SECURITY.md`. Do not include secrets or
private user data in reports.
