# Compatibility policy

ConversaUI follows Semantic Versioning beginning with 1.0.0.

## Public compatibility surface

The following are stable within a major version:

- Names exported from `conversaui.__all__`
- Keyword parameters on exported classes and methods
- Browser request fields documented in the README
- Server-Sent Event types and fields for protocol version 1.x
- Theme names and documented semantic theme tokens

Patch releases fix defects without intentionally changing supported behavior. Minor
releases may add backward-compatible APIs, fields, themes, and event types. Removing
or changing a stable API requires a major release.

## Not covered

Private names beginning with an underscore, generated frontend asset names, CSS class
names, undocumented routes, and roadmap features are not compatibility guarantees.
Security fixes may reject inputs that older versions accepted when that input was
unsafe or invalid.

Python 3.10 through 3.14 are supported for the 1.0 release line.
