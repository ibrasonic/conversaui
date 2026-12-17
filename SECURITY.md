# Security policy

Security fixes are provided for the latest stable minor release. Older releases may
be asked to upgrade before receiving a patch.

Do not open public issues for vulnerabilities. Report them privately to
ibrahim.m.badawy@gmail.com with reproduction steps and affected versions.

ConversaUI renders developer- and backend-supplied text through a restricted Markdown
renderer and DOM sanitizer. Raw active HTML, unsafe URL protocols, and unsupported
attributes are removed before insertion. Applications remain responsible for
authentication, authorization, rate-limiting, persistence, model safety,
uploaded-content inspection, and deployment security. See
[THREAT_MODEL.md](docs/THREAT_MODEL.md).

Attachment limits, MIME allowlists, and file-signature checks reduce the upload
attack surface but do not replace malware scanning or sandboxed document parsers.

Generic link previews do not fetch arbitrary websites. YouTube embeds use the
privacy-enhanced domain and load only after explicit user activation. Opening any
external link or media provider still shares network information with that provider.

Temporary assistant files use unguessable identifiers, a bounded in-memory registry,
safe display filenames, `Cache-Control: private, no-store`, and
`X-Content-Type-Options: nosniff`. These controls do not replace application
authorization. Do not expose a ConversaUI server to untrusted users without
authenticating file and chat routes at the application or deployment boundary.

