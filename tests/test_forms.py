import json
from collections.abc import Mapping, Sequence

import pytest
from starlette.testclient import TestClient

from conversaui import (
    Chat,
    ChatForm,
    FormField,
    FormOption,
    FormSettings,
    FormSubmission,
    FormValue,
    Labels,
    Message,
)


def _form_id(response_text: str) -> str:
    payload = next(
        json.loads(line.removeprefix("data: "))
        for line in response_text.splitlines()
        if line.startswith("data: ") and '"type": "form_message"' in line
    )
    return str(payload["data"]["id"])


def test_form_is_serialized_and_submitted_without_model_history() -> None:
    submissions: list[FormSubmission] = []

    def submit(submission: FormSubmission) -> str:
        submissions.append(submission)
        return "Your private registration was received."

    registration = ChatForm(
        "course_registration",
        "Register for the course",
        [
            FormField(
                "full_name",
                "Full name",
                required=True,
                min_length=2,
                max_length=80,
            ),
            FormField("email", "Email", type="email", required=True),
            FormField(
                "experience",
                "Years of experience",
                type="number",
                min_value=0,
                max_value=50,
            ),
            FormField(
                "track",
                "Learning track",
                type="combobox",
                required=True,
                options=[
                    FormOption("ai", "Artificial intelligence"),
                    FormOption("security", "Cybersecurity"),
                ],
            ),
            FormField(
                "topics",
                "Topics",
                type="checkbox_group",
                options=[
                    FormOption("agents", "AI agents"),
                    FormOption("apis", "Secure APIs"),
                ],
            ),
            FormField(
                "consent",
                "I agree to be contacted",
                type="checkbox",
                required=True,
            ),
            FormField(
                "start_date",
                "Preferred start date",
                type="date",
                min_date="2027-01-01",
                max_date="2027-12-31",
            ),
        ],
        submit,
        description="Complete this secure registration form.",
        submit_label="Send registration",
    )

    def reply(message: str, history: Sequence[Message]) -> ChatForm:
        del message, history
        return registration

    client = TestClient(Chat(reply).app)
    chat_response = client.post(
        "/api/chat",
        json={"message": "Register me", "history": []},
    )

    assert chat_response.status_code == 200
    assert "event: form_message" in chat_response.text
    assert '"name": "course_registration"' in chat_response.text
    assert '"maxLength": 320' in chat_response.text
    form_id = _form_id(chat_response.text)

    private_email = "learner@example.com"
    submit_response = client.post(
        f"/api/forms/{form_id}/submit",
        json={
            "values": {
                "full_name": "Learner Name",
                "email": private_email,
                "experience": 2,
                "track": "ai",
                "topics": ["agents", "apis"],
                "consent": True,
                "start_date": "2027-02-01",
            }
        },
    )

    assert submit_response.status_code == 200
    assert '"input": "form"' in submit_response.text
    assert '"text": "Your private registration was received."' in submit_response.text
    assert private_email not in submit_response.text
    assert submissions == [
        FormSubmission(
            "course_registration",
            {
                "full_name": "Learner Name",
                "email": private_email,
                "experience": 2.0,
                "track": "ai",
                "topics": ("agents", "apis"),
                "consent": True,
                "start_date": "2027-02-01",
            },
        )
    ]
    with pytest.raises(TypeError):
        submissions[0].values["email"] = "changed"  # type: ignore[index]

    replay = client.post(
        f"/api/forms/{form_id}/submit",
        json={"values": {}},
    )
    assert replay.status_code == 409
    assert replay.json() == {"error": "This form has already been submitted."}


def test_invalid_form_fields_are_reported_without_claiming_form() -> None:
    received: list[Mapping[str, FormValue]] = []

    def submit(submission: FormSubmission) -> str:
        received.append(submission.values)
        return "Submitted"

    form = ChatForm(
        "contact",
        "Contact the instructor",
        [
            FormField("email", "Email", type="email", required=True),
            FormField(
                "message",
                "Message",
                type="textarea",
                required=True,
                min_length=10,
                max_length=100,
            ),
        ],
        submit,
    )
    client = TestClient(Chat(lambda message, history: form).app)
    form_id = _form_id(
        client.post("/api/chat", json={"message": "Help", "history": []}).text
    )

    invalid = client.post(
        f"/api/forms/{form_id}/submit",
        json={"values": {"email": "not-an-email", "message": "short"}},
    )

    assert invalid.status_code == 422
    assert invalid.json() == {
        "error": "Review the highlighted fields.",
        "fieldErrors": {
            "email": "Enter a valid email address.",
            "message": "Enter at least 10 characters.",
        },
    }
    assert received == []

    valid = client.post(
        f"/api/forms/{form_id}/submit",
        json={
            "values": {
                "email": "learner@example.com",
                "message": "I need assistance with the course.",
            }
        },
    )
    assert valid.status_code == 200
    assert len(received) == 1


def test_form_rejects_unknown_fields_without_calling_handler() -> None:
    called = False

    def submit(submission: FormSubmission) -> str:
        nonlocal called
        called = True
        return submission.form_name

    form = ChatForm(
        "contact",
        "Contact",
        [FormField("message", "Message")],
        submit,
    )
    client = TestClient(Chat(lambda message, history: form).app)
    form_id = _form_id(
        client.post("/api/chat", json={"message": "Contact", "history": []}).text
    )

    response = client.post(
        f"/api/forms/{form_id}/submit",
        json={"values": {"message": "Hello", "admin": True}},
    )

    assert response.status_code == 422
    assert response.json() == {"error": "Unknown form fields: admin."}
    assert called is False


def test_form_expires_before_values_reach_the_handler(monkeypatch) -> None:
    called = False

    def submit(submission: FormSubmission) -> str:
        nonlocal called
        called = True
        return submission.form_name

    form = ChatForm(
        "contact",
        "Contact",
        [FormField("message", "Message")],
        submit,
    )
    client = TestClient(
        Chat(
            lambda message, history: form,
            form_settings=FormSettings(expires_after_seconds=1),
        ).app
    )
    form_id = _form_id(
        client.post("/api/chat", json={"message": "Contact", "history": []}).text
    )
    monkeypatch.setattr("conversaui.app.time.monotonic", lambda: float("inf"))

    response = client.post(
        f"/api/forms/{form_id}/submit",
        json={"values": {"message": "Hello"}},
    )

    assert response.status_code == 410
    assert response.json() == {
        "error": "This form has expired. Request a new form."
    }
    assert called is False


def test_form_handler_failure_is_explicit_and_cannot_be_replayed() -> None:
    def submit(submission: FormSubmission) -> str:
        del submission
        raise RuntimeError("Registration service unavailable")

    form = ChatForm(
        "registration",
        "Registration",
        [FormField("name", "Name", required=True)],
        submit,
    )
    client = TestClient(Chat(lambda message, history: form).app)
    form_id = _form_id(
        client.post("/api/chat", json={"message": "Register", "history": []}).text
    )

    response = client.post(
        f"/api/forms/{form_id}/submit",
        json={"values": {"name": "Learner"}},
    )
    replay = client.post(
        f"/api/forms/{form_id}/submit",
        json={"values": {"name": "Learner"}},
    )

    assert response.status_code == 200
    assert "event: run_error" in response.text
    assert Labels().backend_error in response.text
    assert "Registration service unavailable" not in response.text
    assert replay.status_code == 409


def test_form_configuration_rejects_unsafe_or_inconsistent_schema() -> None:
    with pytest.raises(ValueError, match="start with a letter"):
        FormField("<script>", "Unsafe")
    with pytest.raises(ValueError, match="requires options"):
        FormField("track", "Track", type="select")
    with pytest.raises(ValueError, match="option values must be unique"):
        FormField(
            "track",
            "Track",
            type="radio",
            options=[FormOption("ai", "AI"), FormOption("ai", "Duplicate")],
        )
    with pytest.raises(ValueError, match="min_length cannot exceed"):
        FormField("name", "Name", min_length=10, max_length=5)

