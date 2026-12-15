# Security policy

Security fixes are provided for the latest stable minor release. Older releases may
be asked to upgrade before receiving a patch.

Do not open public issues for vulnerabilities. Report them privately to
ibrahim.m.badawy@gmail.com with reproduction steps and affected versions.

ConversaUI renders developer- and backend-supplied content using escaped Svelte text
bindings. Applications remain responsible for authentication, authorization,
rate-limiting, persistence, model safety, uploaded-content inspection, and deployment
security. See [THREAT_MODEL.md](docs/THREAT_MODEL.md).

Attachment limits, MIME allowlists, and file-signature checks reduce the upload
attack surface but do not replace malware scanning or sandboxed document parsers.

