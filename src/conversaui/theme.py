from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

BUILT_IN_THEMES = (
    "professional",
    "midnight",
    "ocean",
    "forest",
    "sunset",
    "high-contrast",
)


@dataclass(frozen=True, slots=True)
class Theme:
    name: str = "professional"
    tokens: dict[str, str] = field(default_factory=dict)

    ALLOWED_TOKENS: ClassVar[frozenset[str]] = frozenset(
        {
            "canvas",
            "surface",
            "surface-muted",
            "text",
            "text-muted",
            "border",
            "primary",
            "primary-hover",
            "primary-text",
            "user-surface",
            "assistant-surface",
            "focus",
            "danger",
            "danger-surface",
            "radius",
        }
    )

    def __post_init__(self) -> None:
        if self.name not in BUILT_IN_THEMES:
            choices = ", ".join(BUILT_IN_THEMES)
            raise ValueError(f"Unknown theme {self.name!r}. Available themes: {choices}.")
        unknown = set(self.tokens) - self.ALLOWED_TOKENS
        if unknown:
            choices = ", ".join(sorted(self.ALLOWED_TOKENS))
            raise ValueError(f"Unknown theme tokens: {', '.join(sorted(unknown))}. Use: {choices}.")
        unsafe = [
            token
            for token, value in self.tokens.items()
            if not value.strip() or any(character in value for character in ";{}")
        ]
        if unsafe:
            names = ", ".join(unsafe)
            raise ValueError(
                f"Theme token values cannot be empty or contain CSS delimiters: {names}."
            )

    def css_tokens(self) -> dict[str, str]:
        return {f"--{name}": value for name, value in self.tokens.items()}

