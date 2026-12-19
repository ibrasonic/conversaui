from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

MAX_SLASH_COMMANDS = 20
MAX_SLASH_COMMAND_LENGTH = 50
MAX_SLASH_COMMAND_DESCRIPTION_LENGTH = 200
_SLASH_COMMAND_PATTERN = re.compile(r"/[a-z][a-z0-9_-]*\Z")


@dataclass(frozen=True, slots=True)
class SlashCommand:
    command: str
    description: str

    def __post_init__(self) -> None:
        if not isinstance(self.command, str):
            raise TypeError("SlashCommand command must be a string.")
        if not _SLASH_COMMAND_PATTERN.fullmatch(self.command):
            raise ValueError(
                "SlashCommand command must start with `/`, contain only lowercase "
                "letters, numbers, hyphens, or underscores, and start with a letter."
            )
        if len(self.command) > MAX_SLASH_COMMAND_LENGTH:
            raise ValueError(
                f"SlashCommand command cannot exceed {MAX_SLASH_COMMAND_LENGTH} characters."
            )
        _validate_description(self.description)

    def to_dict(self) -> dict[str, str]:
        return {
            "command": self.command,
            "description": self.description,
        }


def validate_slash_commands(
    commands: Sequence[SlashCommand],
    *,
    message_max_length: int | None,
) -> tuple[SlashCommand, ...]:
    normalized = tuple(commands)
    if not all(isinstance(command, SlashCommand) for command in normalized):
        raise TypeError("slash_commands must contain SlashCommand objects.")
    if len(normalized) > MAX_SLASH_COMMANDS:
        raise ValueError(
            f"Chat cannot contain more than {MAX_SLASH_COMMANDS} slash commands."
        )

    values = [command.command.casefold() for command in normalized]
    if len(values) != len(set(values)):
        raise ValueError("SlashCommand commands must be unique.")

    if message_max_length is not None:
        oversized = [
            command.command
            for command in normalized
            if len(command.command) > message_max_length
        ]
        if oversized:
            raise ValueError(
                "SlashCommand command exceeds MessageInput max_length: "
                + ", ".join(oversized)
                + "."
            )
    return normalized


def _validate_description(value: str) -> None:
    if not isinstance(value, str):
        raise TypeError("SlashCommand description must be a string.")
    if not value.strip():
        raise ValueError("SlashCommand description cannot be empty.")
    if value != value.strip():
        raise ValueError(
            "SlashCommand description cannot start or end with whitespace."
        )
    if len(value) > MAX_SLASH_COMMAND_DESCRIPTION_LENGTH:
        raise ValueError(
            "SlashCommand description cannot exceed "
            f"{MAX_SLASH_COMMAND_DESCRIPTION_LENGTH} characters."
        )
    if any(ord(character) < 32 for character in value):
        raise ValueError("SlashCommand description cannot contain control characters.")
