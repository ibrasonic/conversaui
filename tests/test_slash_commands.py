from collections.abc import Sequence

import pytest
from starlette.testclient import TestClient

from conversaui import Chat, Message, MessageInput, SlashCommand


def reply(message: str, history: Sequence[Message]) -> str:
    del history
    return message


def test_slash_commands_are_serialized() -> None:
    client = TestClient(
        Chat(
            reply,
            slash_commands=[
                SlashCommand("/register", "Open course registration"),
                SlashCommand("/contact", "Contact the team"),
            ],
        ).app
    )

    assert client.get("/api/config").json()["slashCommands"] == [
        {
            "command": "/register",
            "description": "Open course registration",
        },
        {
            "command": "/contact",
            "description": "Contact the team",
        },
    ]


def test_slash_command_is_immutable() -> None:
    command = SlashCommand("/register", "Open course registration")

    with pytest.raises(AttributeError):
        command.command = "/changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("command", "description", "error"),
    [
        ("register", "Open registration", "must start with"),
        ("/", "Open registration", "must start with"),
        ("/Register", "Open registration", "must start with"),
        ("/register now", "Open registration", "must start with"),
        ("/register!", "Open registration", "must start with"),
        ("/1register", "Open registration", "must start with"),
        ("/register", "", "description cannot be empty"),
        ("/register", " Description", "cannot start or end"),
        ("/register", "Description\n", "cannot start or end"),
        ("/register", "x" * 201, "cannot exceed 200"),
    ],
)
def test_slash_command_rejects_invalid_values(
    command: str,
    description: str,
    error: str,
) -> None:
    with pytest.raises(ValueError, match=error):
        SlashCommand(command, description)


def test_slash_command_rejects_non_string_values() -> None:
    with pytest.raises(TypeError, match="command must be a string"):
        SlashCommand(1, "Description")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="description must be a string"):
        SlashCommand("/register", 1)  # type: ignore[arg-type]


def test_slash_commands_reject_duplicates() -> None:
    command = SlashCommand("/register", "Open registration")

    with pytest.raises(ValueError, match="commands must be unique"):
        Chat(reply, slash_commands=[command, command])


def test_slash_commands_are_bounded() -> None:
    commands = [
        SlashCommand(f"/command-{index}", f"Run command {index}")
        for index in range(21)
    ]

    with pytest.raises(ValueError, match="more than 20"):
        Chat(reply, slash_commands=commands)


def test_slash_commands_reject_unknown_objects() -> None:
    with pytest.raises(TypeError, match="must contain SlashCommand objects"):
        Chat(reply, slash_commands=["/register"])  # type: ignore[list-item]


def test_slash_command_respects_message_length_limit() -> None:
    with pytest.raises(
        ValueError,
        match=r"exceeds MessageInput max_length: /register",
    ):
        Chat(
            reply,
            message_input=MessageInput(max_length=5),
            slash_commands=[
                SlashCommand("/register", "Open registration"),
            ],
        )
