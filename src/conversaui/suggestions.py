from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

MAX_SUGGESTED_PROMPTS = 8
MAX_SUGGESTED_PROMPT_LABEL_LENGTH = 100
MAX_SUGGESTED_PROMPT_LENGTH = 2_000


@dataclass(frozen=True, slots=True)
class SuggestedPrompt:
    label: str
    prompt: str

    def __post_init__(self) -> None:
        _validate_text(
            self.label,
            "SuggestedPrompt label",
            MAX_SUGGESTED_PROMPT_LABEL_LENGTH,
        )
        _validate_text(
            self.prompt,
            "SuggestedPrompt prompt",
            MAX_SUGGESTED_PROMPT_LENGTH,
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "label": self.label,
            "prompt": self.prompt,
        }


def validate_suggested_prompts(
    prompts: Sequence[SuggestedPrompt],
    *,
    message_max_length: int | None,
) -> tuple[SuggestedPrompt, ...]:
    normalized = tuple(prompts)
    if not all(isinstance(prompt, SuggestedPrompt) for prompt in normalized):
        raise TypeError("suggested_prompts must contain SuggestedPrompt objects.")
    if len(normalized) > MAX_SUGGESTED_PROMPTS:
        raise ValueError(
            f"Chat cannot contain more than {MAX_SUGGESTED_PROMPTS} suggested prompts."
        )

    labels = [prompt.label.casefold() for prompt in normalized]
    if len(labels) != len(set(labels)):
        raise ValueError("SuggestedPrompt labels must be unique.")

    prompt_values = [prompt.prompt.casefold() for prompt in normalized]
    if len(prompt_values) != len(set(prompt_values)):
        raise ValueError("SuggestedPrompt prompts must be unique.")

    if message_max_length is not None:
        oversized = [
            prompt.label
            for prompt in normalized
            if len(prompt.prompt) > message_max_length
        ]
        if oversized:
            raise ValueError(
                "SuggestedPrompt prompt exceeds MessageInput max_length: "
                + ", ".join(oversized)
                + "."
            )
    return normalized


def _validate_text(value: str, name: str, max_length: int | None = None) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string.")
    if not value.strip():
        raise ValueError(f"{name} cannot be empty.")
    if value != value.strip():
        raise ValueError(f"{name} cannot start or end with whitespace.")
    if max_length is not None and len(value) > max_length:
        raise ValueError(f"{name} cannot exceed {max_length} characters.")
    if any(ord(character) < 32 for character in value):
        raise ValueError(f"{name} cannot contain control characters.")
