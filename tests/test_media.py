import json
from collections.abc import Sequence

import pytest
from starlette.testclient import TestClient

from conversaui import Chat, ChatFile, Labels, Message, RichContent


def reply_with_file(message: str, history: Sequence[Message]) -> ChatFile:
    del message, history
    return ChatFile(
        b"\x89PNG\r\n\x1a\nimage",
        filename="../../result.png",
        content_type="image/png",
        label="Generated chart",
    )


def test_chat_file_is_streamed_previewed_and_downloaded_temporarily() -> None:
    client = TestClient(Chat(reply_with_file).app)

    response = client.post("/api/chat", json={"message": "Create a chart", "history": []})

    assert response.status_code == 200
    event_payload = next(
        line.removeprefix("data: ")
        for line in response.text.splitlines()
        if line.startswith("data: ") and '"type": "file_message"' in line
    )
    event = json.loads(event_payload)["data"]
    assert event == {
        "url": event["url"],
        "downloadUrl": f"{event['url']}?download=1",
        "filename": "result.png",
        "contentType": "image/png",
        "size": 13,
        "label": "Generated chart",
        "previewable": True,
    }

    preview = client.get(event["url"])
    assert preview.status_code == 200
    assert preview.content == b"\x89PNG\r\n\x1a\nimage"
    assert preview.headers["cache-control"] == "private, no-store"
    assert preview.headers["x-content-type-options"] == "nosniff"
    assert preview.headers["content-disposition"].startswith("inline;")

    download = client.get(event["downloadUrl"])
    assert download.status_code == 200
    assert download.headers["content-disposition"].startswith("attachment;")


def test_non_media_chat_file_is_download_only() -> None:
    def file_reply(message: str, history: Sequence[Message]) -> ChatFile:
        del message, history
        return ChatFile(
            b"report",
            filename="report.html",
            content_type="text/html",
        )

    client = TestClient(Chat(file_reply).app)
    response = client.post("/api/chat", json={"message": "Report", "history": []})
    payload = next(
        json.loads(line.removeprefix("data: "))["data"]
        for line in response.text.splitlines()
        if line.startswith("data: ") and '"type": "file_message"' in line
    )

    assert payload["previewable"] is False
    served = client.get(payload["url"])
    assert served.headers["content-disposition"].startswith("attachment;")


def test_chat_file_validation() -> None:
    with pytest.raises(ValueError, match="filename is required"):
        ChatFile(b"content")
    with pytest.raises(ValueError, match="cannot be empty"):
        ChatFile(b"", filename="empty.txt", content_type="text/plain")
    with pytest.raises(ValueError, match="valid MIME"):
        ChatFile(b"content", filename="file", content_type="invalid")
    with pytest.raises(ValueError, match="does not match"):
        ChatFile(b"not an image", filename="fake.png", content_type="image/png")


def test_rich_content_configuration_is_serialized_and_validated() -> None:
    chat = Chat(
        lambda message, history: message,
        rich_content=RichContent(
            markdown=False,
            hyperlinks=False,
            link_previews=False,
            youtube_previews=False,
            media_previews=False,
            downloads=False,
            max_link_previews=0,
            video_seek_seconds=10,
            max_temporary_files=2,
            max_temporary_file_size=1024,
            max_temporary_file_bytes=2048,
        ),
    )

    assert TestClient(chat.app).get("/api/config").json()["richContent"] == {
        "markdown": False,
        "hyperlinks": False,
        "linkPreviews": False,
        "youtubePreviews": False,
        "mediaPreviews": False,
        "downloads": False,
        "maxLinkPreviews": 0,
        "videoSeekSeconds": 10,
    }

    with pytest.raises(ValueError, match="cannot be negative"):
        RichContent(max_link_previews=-1)
    with pytest.raises(ValueError, match="greater than zero"):
        RichContent(video_seek_seconds=0)
    with pytest.raises(ValueError, match="at least max_temporary_file_size"):
        RichContent(
            max_temporary_file_size=1024,
            max_temporary_file_bytes=512,
        )


def test_temporary_chat_file_size_limit_is_enforced() -> None:
    def large_file(message: str, history: Sequence[Message]) -> ChatFile:
        del message, history
        return ChatFile(
            b"too large",
            filename="large.txt",
            content_type="text/plain",
        )

    client = TestClient(
        Chat(
            large_file,
            rich_content=RichContent(
                max_temporary_file_size=4,
                max_temporary_file_bytes=8,
            ),
        ).app
    )

    response = client.post("/api/chat", json={"message": "File", "history": []})

    assert "event: run_error" in response.text
    assert Labels().backend_error in response.text
    assert "exceeds the configured 4 byte limit" not in response.text
