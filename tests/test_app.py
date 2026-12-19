import json
import logging
from collections.abc import Sequence
from contextlib import nullcontext

import pytest
from starlette.testclient import TestClient

from conversaui import (
    AudioUpload,
    Chat,
    Conversation,
    ConversationHistory,
    Labels,
    Message,
    MessageInput,
    Shortcuts,
    Sound,
    Sounds,
    VoiceInput,
    VoiceNote,
)
from conversaui.app import _open_browser_when_ready


def reply(message: str, history: Sequence[Message]) -> str:
    return f"Reply to {message}; history={len(history)}"


def test_default_browser_opens_after_server_is_ready(monkeypatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(
        "conversaui.app.urlopen",
        lambda url, timeout: nullcontext(),
    )
    monkeypatch.setattr(
        "conversaui.app.webbrowser.open",
        lambda url: opened.append(url) is None or True,
    )

    _open_browser_when_ready("http://127.0.0.1:7860/", attempts=1, delay=0)

    assert opened == ["http://127.0.0.1:7860/"]


def test_config() -> None:
    client = TestClient(Chat(reply, title="Test assistant", theme="ocean").app)

    response = client.get("/api/config")

    assert response.status_code == 200
    assert response.json()["title"] == "Test assistant"
    assert response.json()["theme"] == "ocean"
    assert response.json()["themeTokens"] == {}
    assert response.json()["showCopyButton"] is True
    assert response.json()["showSoundToggle"] is True
    assert response.json()["voice"] == {"enabled": False}
    assert response.json()["attachments"] == {"enabled": False}
    assert response.json()["suggestedPrompts"] == []
    assert response.json()["slashCommands"] == []
    assert response.json()["conversationHistory"] == {"enabled": False}


def test_frontend_entry_revalidates_bundled_assets() -> None:
    response = TestClient(Chat(reply).app).get("/")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"
    assert 'src="/assets/index-' in response.text


def test_conversation_history_is_absent_until_configured() -> None:
    client = TestClient(Chat(reply).app)

    response = client.get("/api/conversations")

    assert response.status_code == 404
    assert response.json() == {
        "error": "No conversation history backend is configured."
    }


def test_backend_conversation_history_is_serialized() -> None:
    conversations = [
        Conversation(
            "welcome",
            "Welcome conversation",
            [
                Message(role="user", content="Hello"),
                Message(role="assistant", content="Welcome!"),
            ],
        )
    ]
    chat = Chat(
        reply,
        conversation_history=ConversationHistory(lambda: conversations),
    )
    client = TestClient(chat.app)

    assert client.get("/api/config").json()["conversationHistory"] == {
        "enabled": True
    }
    response = client.get("/api/conversations")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "welcome",
            "title": "Welcome conversation",
            "messages": [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Welcome!"},
            ],
        }
    ]


def test_conversation_history_rejects_duplicate_ids() -> None:
    conversations = [
        Conversation("duplicate", "First", []),
        Conversation("duplicate", "Second", []),
    ]
    client = TestClient(
        Chat(
            reply,
            conversation_history=ConversationHistory(lambda: conversations),
        ).app
    )

    response = client.get("/api/conversations")

    assert response.status_code == 500
    assert response.json() == {
        "error": Labels().backend_error
    }


def test_conversation_rejects_unknown_message_roles() -> None:
    with pytest.raises(ValueError, match="role `user` or `assistant`"):
        Conversation(
            "invalid",
            "Invalid",
            [Message(role="system", content="Hidden instructions")],
        )


def test_default_sounds_are_bundled_and_served() -> None:
    client = TestClient(Chat(reply).app)

    sounds = client.get("/api/config").json()["sounds"]

    assert set(sounds) == {
        "sent",
        "received",
        "error",
        "recording_start",
        "recording_stop",
    }
    for name in sounds:
        response = client.get(f"/assets/brand/sound-{name}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"
        assert response.content


def test_chat_stream() -> None:
    client = TestClient(Chat(reply).app)

    response = client.post("/api/chat", json={"message": "Hello", "history": []})

    assert response.status_code == 200
    assert "event: run_started" in response.text
    assert '"text": "Reply to Hello; history=0"' in response.text
    assert '"protocol_version": "1.0"' in response.text
    assert "event: run_finished" in response.text


def test_chat_rejects_non_object_json() -> None:
    client = TestClient(Chat(reply).app)

    response = client.post("/api/chat", json=["not", "an", "object"])

    assert response.status_code == 422
    assert response.json() == {"error": "Request body must be a JSON object."}


def test_chat_handler_can_return_generated_voice_note() -> None:
    def voice_reply(message: str, history: Sequence[Message]) -> VoiceNote:
        del message, history
        return VoiceNote(
            b"generated speech",
            content_type="audio/mpeg",
            transcript="Spoken response",
            input_transcript="Speak",
            label="Assistant voice note",
        )

    client = TestClient(Chat(voice_reply).app)

    response = client.post("/api/chat", json={"message": "Speak", "history": []})

    assert response.status_code == 200
    assert "event: audio_message" in response.text
    assert '"contentType": "audio/mpeg"' in response.text
    assert '"transcript": "Spoken response"' in response.text
    assert '"inputTranscript": "Speak"' in response.text
    event_payload = next(
        line.removeprefix("data: ")
        for line in response.text.splitlines()
        if line.startswith("data: ") and '"type": "audio_message"' in line
    )
    audio_url = json.loads(event_payload)["data"]["url"]

    audio_response = client.get(audio_url)

    assert audio_response.status_code == 200
    assert audio_response.content == b"generated speech"
    assert audio_response.headers["content-type"] == "audio/mpeg"


def test_chat_handler_can_return_remote_voice_note() -> None:
    def voice_reply(message: str, history: Sequence[Message]) -> VoiceNote:
        del message, history
        return VoiceNote("https://cdn.example.com/reply.mp3")

    client = TestClient(Chat(voice_reply).app)

    response = client.post("/api/chat", json={"message": "Speak", "history": []})

    assert '"url": "https://cdn.example.com/reply.mp3"' in response.text


def test_empty_message_is_rejected() -> None:
    client = TestClient(Chat(reply).app)

    response = client.post("/api/chat", json={"message": " ", "history": []})

    assert response.status_code == 422
    assert response.json() == {"error": "`message` must be a non-empty string."}


def test_message_input_limit_is_serialized_and_enforced() -> None:
    client = TestClient(Chat(reply, message_input=MessageInput(max_length=5)).app)

    config = client.get("/api/config").json()["messageInput"]
    response = client.post(
        "/api/chat",
        json={"message": "123456", "history": []},
    )

    assert config == {"maxLength": 5, "showCharacterCount": False}
    assert response.status_code == 422
    assert response.json() == {
        "error": "`message` cannot exceed 5 characters."
    }


def test_missing_brand_asset_returns_404() -> None:
    client = TestClient(Chat(reply).app)

    response = client.get("/assets/brand/logo")

    assert response.status_code == 404
    assert response.text == "Asset not found."


def test_copy_button_can_be_hidden() -> None:
    client = TestClient(Chat(reply, show_copy_button=False).app)

    response = client.get("/api/config")

    assert response.json()["showCopyButton"] is False


def test_sound_toggle_can_be_hidden_without_disabling_sounds() -> None:
    client = TestClient(Chat(reply, show_sound_toggle=False).app)

    config = client.get("/api/config").json()

    assert config["showSoundToggle"] is False
    assert config["sounds"]


def test_audio_handler_receives_raw_recording() -> None:
    received: list[tuple[AudioUpload, Sequence[Message]]] = []

    def handle_voice_note(
        upload: AudioUpload,
        history: Sequence[Message],
    ) -> str:
        received.append((upload, history))
        return "Agent response"

    chat = Chat(reply, voice=VoiceInput(handler=handle_voice_note))
    client = TestClient(chat.app)

    response = client.post(
        "/api/audio",
        files={
            "audio": ("voice-note.webm", b"audio bytes", "audio/webm"),
        },
        data={"history": '[{"role":"assistant","content":"Welcome"}]'},
    )

    assert response.status_code == 200
    assert '"text": "Agent response"' in response.text
    assert received == [
        (
            AudioUpload(
                content=b"audio bytes",
                content_type="audio/webm",
                filename="voice-note.webm",
            ),
            [Message(role="assistant", content="Welcome")],
        )
    ]


def test_audio_handler_errors_are_redacted() -> None:
    def handle_voice_note(
        upload: AudioUpload,
        history: Sequence[Message],
    ) -> str:
        del upload, history
        raise RuntimeError("Transcription service unavailable")

    client = TestClient(Chat(reply, voice=VoiceInput(handler=handle_voice_note)).app)

    response = client.post(
        "/api/audio",
        files={"audio": ("voice.webm", b"audio", "audio/webm")},
        data={"history": "[]"},
    )

    assert response.status_code == 200
    assert "event: run_error" in response.text
    assert Labels().backend_error in response.text
    assert "Transcription service unavailable" not in response.text


def test_chat_handler_errors_are_logged_and_customer_safe(caplog) -> None:
    def failing_reply(message: str, history: Sequence[Message]) -> str:
        del message, history
        raise RuntimeError("Provider API key ending in secret-123 was rejected")

    labels = Labels(
        backend_error="Please try again soon. The issue has been recorded."
    )
    client = TestClient(Chat(failing_reply, labels=labels).app)

    with caplog.at_level(logging.ERROR, logger="conversaui.app"):
        response = client.post(
            "/api/chat",
            json={"message": "Hello", "history": []},
        )

    assert response.status_code == 200
    assert "event: run_error" in response.text
    assert labels.backend_error in response.text
    assert "secret-123" not in response.text
    assert "secret-123" in caplog.text


def test_audio_upload_size_is_enforced() -> None:
    def handle_voice_note(
        upload: AudioUpload,
        history: Sequence[Message],
    ) -> str:
        del history
        return str(len(upload.content))

    voice = VoiceInput(handler=handle_voice_note, max_bytes=4)
    client = TestClient(Chat(reply, voice=voice).app)

    response = client.post(
        "/api/audio",
        files={"audio": ("voice.webm", b"too large", "audio/webm")},
        data={"history": "[]"},
    )

    assert response.status_code == 413
    assert response.json() == {"error": "Audio upload exceeds 4 bytes."}


def test_audio_mime_type_is_enforced() -> None:
    def handle_voice_note(
        upload: AudioUpload,
        history: Sequence[Message],
    ) -> str:
        del upload, history
        return "unused"

    client = TestClient(Chat(reply, voice=VoiceInput(handler=handle_voice_note)).app)

    response = client.post(
        "/api/audio",
        files={"audio": ("voice.wav", b"audio", "audio/wav")},
        data={"history": "[]"},
    )

    assert response.status_code == 415
    assert response.json() == {
        "error": "Unsupported voice-note MIME type: audio/wav."
    }


def test_recording_sounds_and_volume_are_in_config(tmp_path) -> None:
    start = tmp_path / "start.mp3"
    stop = tmp_path / "stop.mp3"
    start.write_bytes(b"start")
    stop.write_bytes(b"stop")
    sounds = Sounds(
        recording_start=Sound(start, volume=0.4),
        recording_stop=Sound(stop, volume=0.8),
    )
    client = TestClient(Chat(reply, sounds=sounds).app)

    response = client.get("/api/config")

    assert response.json()["sounds"] == {
        "recording_start": {
            "url": "/assets/brand/sound-recording_start",
            "volume": 0.4,
        },
        "recording_stop": {
            "url": "/assets/brand/sound-recording_stop",
            "volume": 0.8,
        },
    }


def test_external_voice_endpoint_is_sent_to_browser() -> None:
    voice = VoiceInput(
        endpoint="https://api.example.com/voice-note",
        autoplay_responses=True,
        show_transcripts=True,
    )
    client = TestClient(Chat(reply, voice=voice).app)

    response = client.get("/api/config")

    assert response.json()["voice"] == {
        "enabled": True,
        "endpoint": "https://api.example.com/voice-note",
        "autoplayResponses": True,
        "showTranscripts": True,
        "maxSeconds": 120,
        "mimeTypes": [
            "audio/webm;codecs=opus",
            "audio/webm",
            "audio/mp4",
        ],
    }


def test_voice_transcripts_are_hidden_by_default() -> None:
    voice = VoiceInput(endpoint="https://api.example.com/voice-note")
    client = TestClient(Chat(reply, voice=voice).app)

    response = client.get("/api/config")

    assert response.json()["voice"]["autoplayResponses"] is True
    assert response.json()["voice"]["showTranscripts"] is False


def test_shortcuts_are_sent_to_browser() -> None:
    shortcuts = Shortcuts(
        focus_composer="Alt+I",
        toggle_recording="Alt+R",
        copy_last_message="Control+Shift+C",
    )
    client = TestClient(Chat(reply, shortcuts=shortcuts).app)

    response = client.get("/api/config")

    assert response.json()["shortcuts"]["focusComposer"] == "Alt+I"
    assert response.json()["shortcuts"]["focusHistory"] == "Alt+1"
    assert response.json()["shortcuts"]["focusMessages"] == "Alt+2"
    assert response.json()["shortcuts"]["openAttachments"] == "Alt+A"
    assert response.json()["shortcuts"]["toggleRecording"] == "Alt+R"
    assert response.json()["shortcuts"]["copyLastMessage"] == "Control+Shift+C"

