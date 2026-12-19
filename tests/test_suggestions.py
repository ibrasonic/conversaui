from collections.abc import Sequence

import pytest
from starlette.testclient import TestClient

from conversaui import Chat, Message, MessageInput, SuggestedPrompt


def reply(message: str, history: Sequence[Message]) -> str:
    del history
    return message


def test_suggested_prompts_are_serialized() -> None:
    client = TestClient(
        Chat(
            reply,
            suggested_prompts=[
                SuggestedPrompt(
                    "Explore available courses",
                    "What courses are currently available?",
                ),
                SuggestedPrompt(
                    "Learn about AI agents",
                    "How do AI agents work?",
                ),
            ],
        ).app
    )

    assert client.get("/api/config").json()["suggestedPrompts"] == [
        {
            "label": "Explore available courses",
            "prompt": "What courses are currently available?",
        },
        {
            "label": "Learn about AI agents",
            "prompt": "How do AI agents work?",
        },
    ]


def test_suggested_prompt_is_immutable() -> None:
    prompt = SuggestedPrompt("Explore courses", "What courses are available?")

    with pytest.raises(AttributeError):
        prompt.label = "Changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("label", "prompt", "error"),
    [
        ("", "Valid prompt", "label cannot be empty"),
        ("Label", " ", "prompt cannot be empty"),
        (" Label", "Valid prompt", "label cannot start or end"),
        ("Label", "Valid prompt\n", "prompt cannot start or end"),
        ("x" * 101, "Valid prompt", "cannot exceed 100"),
        ("Label", "x" * 2_001, "cannot exceed 2000"),
    ],
)
def test_suggested_prompt_rejects_invalid_text(
    label: str,
    prompt: str,
    error: str,
) -> None:
    with pytest.raises(ValueError, match=error):
        SuggestedPrompt(label, prompt)


def test_suggested_prompts_reject_duplicates() -> None:
    with pytest.raises(ValueError, match="labels must be unique"):
        Chat(
            reply,
            suggested_prompts=[
                SuggestedPrompt("Explore courses", "Show available courses."),
                SuggestedPrompt("EXPLORE COURSES", "Show course details."),
            ],
        )

    with pytest.raises(ValueError, match="prompts must be unique"):
        Chat(
            reply,
            suggested_prompts=[
                SuggestedPrompt("Explore courses", "Show available courses."),
                SuggestedPrompt("Course catalog", "SHOW AVAILABLE COURSES."),
            ],
        )


def test_suggested_prompts_are_bounded() -> None:
    prompts = [
        SuggestedPrompt(f"Prompt {index}", f"Question {index}")
        for index in range(9)
    ]

    with pytest.raises(ValueError, match="more than 8"):
        Chat(reply, suggested_prompts=prompts)


def test_suggested_prompts_reject_unknown_objects() -> None:
    with pytest.raises(TypeError, match="must contain SuggestedPrompt objects"):
        Chat(reply, suggested_prompts=["Not a suggested prompt"])  # type: ignore[list-item]


def test_suggested_prompt_respects_message_length_limit() -> None:
    with pytest.raises(
        ValueError,
        match="exceeds MessageInput max_length: Long question",
    ):
        Chat(
            reply,
            message_input=MessageInput(max_length=5),
            suggested_prompts=[
                SuggestedPrompt("Long question", "Sixteen letters"),
            ],
        )
