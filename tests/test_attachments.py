from collections.abc import Sequence

import pytest
from starlette.testclient import TestClient

from conversaui import (
    AttachmentInput,
    AttachmentUpload,
    Chat,
    Labels,
    Message,
    MessageInput,
)


def reply(message: str, history: Sequence[Message]) -> str:
    del history
    return message


def test_attachment_handler_receives_validated_files_and_message() -> None:
    received: list[tuple[str, Sequence[AttachmentUpload], Sequence[Message]]] = []

    def handle_attachments(
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> str:
        received.append((message, attachments, history))
        return f"Received {len(attachments)} attachments"

    client = TestClient(
        Chat(
            reply,
            attachments=AttachmentInput(handler=handle_attachments),
        ).app
    )

    response = client.post(
        "/api/attachments",
        data={
            "message": "Review these",
            "history": '[{"role":"assistant","content":"Ready"}]',
        },
        files=[
            (
                "attachments",
                ("../../lesson.txt", b"Accessible lesson", "text/plain"),
            ),
            (
                "attachments",
                (
                    "..\\..\\diagram.png",
                    b"\x89PNG\r\n\x1a\nimage",
                    "image/png",
                ),
            ),
        ],
    )

    assert response.status_code == 200
    assert '"text": "Received 2 attachments"' in response.text
    message, uploads, history = received[0]
    assert message == "Review these"
    assert uploads == [
        AttachmentUpload(
            content=b"Accessible lesson",
            content_type="text/plain",
            filename="lesson.txt",
        ),
        AttachmentUpload(
            content=b"\x89PNG\r\n\x1a\nimage",
            content_type="image/png",
            filename="diagram.png",
        ),
    ]
    assert [upload.size for upload in uploads] == [17, 13]
    assert history == [Message(role="assistant", content="Ready")]


def test_attachment_message_uses_the_configured_input_limit() -> None:
    client = TestClient(
        Chat(
            reply,
            attachments=AttachmentInput(handler=lambda message, files, history: "ok"),
            message_input=MessageInput(max_length=5),
        ).app
    )

    response = client.post(
        "/api/attachments",
        data={"message": "123456", "history": "[]"},
        files={"attachments": ("lesson.txt", b"lesson", "text/plain")},
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": "`message` cannot exceed 5 characters."
    }


def test_attachment_config_is_opt_in_and_serialized() -> None:
    assert TestClient(Chat(reply).app).get("/api/config").json()["attachments"] == {
        "enabled": False
    }

    attachment_input = AttachmentInput(
        endpoint="https://api.example.com/attachments",
        max_files=2,
        max_file_size=1024,
        max_total_size=2048,
        mime_types=("application/pdf", "text/plain"),
    )
    config = TestClient(
        Chat(reply, attachments=attachment_input).app
    ).get("/api/config").json()["attachments"]

    assert config == {
        "enabled": True,
        "endpoint": "https://api.example.com/attachments",
        "maxFiles": 2,
        "maxFileSize": 1024,
        "maxTotalSize": 2048,
        "mimeTypes": ["application/pdf", "text/plain"],
    }


@pytest.mark.parametrize(
    ("filename", "content", "content_type"),
    [
        ("fake.png", b"not a png", "image/png"),
        ("fake.jpg", b"not a jpeg", "image/jpeg"),
        ("fake.gif", b"not a gif", "image/gif"),
        ("fake.webp", b"not webp", "image/webp"),
        ("fake.mp4", b"not mp4", "video/mp4"),
        ("fake.webm", b"not webm", "video/webm"),
        ("fake.pdf", b"not a pdf", "application/pdf"),
        ("binary.txt", b"text\x00binary", "text/plain"),
        ("invalid.txt", b"\xff\xfe", "text/plain"),
    ],
)
def test_attachment_content_must_match_declared_type(
    filename: str,
    content: bytes,
    content_type: str,
) -> None:
    def handler(
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> str:
        del message, attachments, history
        return "unused"

    client = TestClient(
        Chat(reply, attachments=AttachmentInput(handler=handler)).app
    )

    response = client.post(
        "/api/attachments",
        data={"message": "", "history": "[]"},
        files={"attachments": (filename, content, content_type)},
    )

    assert response.status_code == 415
    assert "content does not match its declared MIME type" in response.json()["error"]


def test_attachment_mime_allowlist_is_enforced() -> None:
    def handler(
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> str:
        del message, attachments, history
        return "unused"

    client = TestClient(
        Chat(
            reply,
            attachments=AttachmentInput(
                handler=handler,
                mime_types=("application/pdf",),
            ),
        ).app
    )

    response = client.post(
        "/api/attachments",
        data={"message": "", "history": "[]"},
        files={"attachments": ("notes.txt", b"notes", "text/plain")},
    )

    assert response.status_code == 415
    assert response.json() == {
        "error": "Unsupported attachment MIME type: text/plain."
    }


def test_attachment_file_and_total_size_limits_are_enforced() -> None:
    def handler(
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> str:
        del message, attachments, history
        return "unused"

    file_limited = TestClient(
        Chat(
            reply,
            attachments=AttachmentInput(
                handler=handler,
                max_file_size=4,
                max_total_size=8,
            ),
        ).app
    )
    response = file_limited.post(
        "/api/attachments",
        data={"message": "", "history": "[]"},
        files={"attachments": ("notes.txt", b"large", "text/plain")},
    )
    assert response.status_code == 413
    assert response.json() == {
        "error": "Attachment 'notes.txt' exceeds 4 bytes."
    }

    total_limited = TestClient(
        Chat(
            reply,
            attachments=AttachmentInput(
                handler=handler,
                max_files=2,
                max_file_size=4,
                max_total_size=6,
            ),
        ).app
    )
    response = total_limited.post(
        "/api/attachments",
        data={"message": "", "history": "[]"},
        files=[
            ("attachments", ("one.txt", b"four", "text/plain")),
            ("attachments", ("two.txt", b"more", "text/plain")),
        ],
    )
    assert response.status_code == 413
    assert response.json() == {
        "error": "Combined attachments exceed 6 bytes."
    }


def test_attachment_count_and_request_limits_are_enforced() -> None:
    def handler(
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> str:
        del message, attachments, history
        return "unused"

    attachment_input = AttachmentInput(
        handler=handler,
        max_files=1,
        max_file_size=4,
        max_total_size=4,
    )
    client = TestClient(Chat(reply, attachments=attachment_input).app)

    response = client.post(
        "/api/attachments",
        data={"message": "", "history": "[]"},
        files=[
            ("attachments", ("one.txt", b"one", "text/plain")),
            ("attachments", ("two.txt", b"two", "text/plain")),
        ],
    )
    assert response.status_code == 413
    assert "Maximum number of files is 1" in response.json()["error"]

    response = client.post(
        "/api/attachments",
        content=b"",
        headers={"content-length": str(300 * 1024)},
    )
    assert response.status_code == 413
    assert response.json() == {
        "error": f"Attachment request exceeds {4 + 256 * 1024} bytes."
    }


def test_attachment_input_rejects_unsafe_or_invalid_configuration() -> None:
    with pytest.raises(ValueError, match="only supports content-validated MIME"):
        AttachmentInput(
            endpoint="https://api.example.com/attachments",
            mime_types=("text/html",),
        )
    with pytest.raises(ValueError, match="at least max_file_size"):
        AttachmentInput(
            endpoint="https://api.example.com/attachments",
            max_file_size=10,
            max_total_size=9,
        )
    with pytest.raises(ValueError, match="either `handler` or `endpoint`"):
        AttachmentInput(
            handler=lambda message, attachments, history: "unused",
            endpoint="https://api.example.com/attachments",
        )


def test_attachment_handler_errors_are_redacted() -> None:
    def handler(
        message: str,
        attachments: Sequence[AttachmentUpload],
        history: Sequence[Message],
    ) -> str:
        del message, attachments, history
        raise RuntimeError("Document processor unavailable")

    client = TestClient(
        Chat(reply, attachments=AttachmentInput(handler=handler)).app
    )

    response = client.post(
        "/api/attachments",
        data={"message": "", "history": "[]"},
        files={"attachments": ("notes.txt", b"notes", "text/plain")},
    )

    assert response.status_code == 200
    assert "event: run_error" in response.text
    assert Labels().backend_error in response.text
    assert "Document processor unavailable" not in response.text
