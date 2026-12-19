from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse
from starlette.routing import Route

import conversaui as ui

connector_states = {"calendar": False, "drive": True}
connector_accounts = {
    "calendar": "l***@example.com",
    "drive": "c***@example.com",
}


def connector_id(request: Request) -> str:
    identifier = request.path_params["connector_id"]
    if identifier not in connector_states:
        raise HTTPException(status_code=404)
    return identifier


async def connector_status(request: Request) -> JSONResponse:
    identifier = connector_id(request)
    if connector_states[identifier]:
        return JSONResponse(
            {
                "state": "connected",
                "accountLabel": connector_accounts[identifier],
            }
        )
    return JSONResponse({"state": "available"})


async def connect_connector(request: Request) -> RedirectResponse:
    connector_states[connector_id(request)] = True
    return RedirectResponse("/", status_code=303)


async def disconnect_connector(request: Request) -> JSONResponse:
    connector_states[connector_id(request)] = False
    return JSONResponse({"state": "disconnected"})


def handle_registration(submission):
    return (
        "Your registration was received securely. "
        "The submitted values were not added to the AI conversation."
    )


registration_form = ui.ChatForm(
    "course_registration",
    "Register for the course",
    [
        ui.FormField(
            "full_name",
            "Full name",
            required=True,
            min_length=2,
            max_length=80,
        ),
        ui.FormField("email", "Email address", type="email", required=True),
        ui.FormField(
            "experience",
            "Experience level",
            type="combobox",
            required=True,
            options=[
                ui.FormOption("beginner", "Beginner"),
                ui.FormOption("intermediate", "Intermediate"),
                ui.FormOption("advanced", "Advanced"),
            ],
        ),
        ui.FormField(
            "goals",
            "What would you like to learn?",
            type="textarea",
            required=True,
            min_length=10,
            max_length=500,
        ),
        ui.FormField(
            "consent",
            "I agree to be contacted about this course",
            type="checkbox",
            required=True,
        ),
    ],
    handle_registration,
    description=(
        "Complete the fields below. Your answers are sent directly to the "
        "application, not to the AI."
    ),
    submit_label="Send registration",
    success_message="Registration sent.",
)


def reply(message, history):
    if message == "Backend error":
        raise RuntimeError("Provider account internal diagnostic must stay private")
    if message in {"Register for a course", "/register"}:
        return registration_form
    if message in {"Send a file", "/file"}:
        return ui.ChatFile(
            b"Temporary assistant file",
            filename="assistant-note.txt",
            content_type="text/plain",
            label="Assistant note",
        )
    if message == "/help":
        return "Use the available commands to register or request a demonstration file."
    if message.startswith("# Course"):
        return message
    return f"You said: {message}"


def handle_voice_note(upload, history):
    del history
    return ui.VoiceNote(
        upload.content,
        content_type=upload.content_type,
        transcript=f"Echoed a {len(upload.content)} byte voice note",
        input_transcript="Recorded voice note",
        label="Assistant voice reply",
    )


def handle_attachments(message, attachments, history):
    del history
    names = ", ".join(attachment.filename for attachment in attachments)
    return (
        f"Received {names} ({sum(attachment.size for attachment in attachments)} bytes)"
        f"{f' with message: {message}' if message else ''}"
    )


def load_conversations():
    return [
        ui.Conversation(
            "welcome",
            "Welcome",
            [
                ui.Message(role="user", content="Hello"),
                ui.Message(role="assistant", content="Welcome to the assistant."),
            ],
        ),
        ui.Conversation(
            "accessibility",
            "Accessibility",
            [
                ui.Message(role="user", content="How do keyboard shortcuts work?"),
                ui.Message(
                    role="assistant",
                    content="Use Alt+1 for history, Alt+2 for messages, and Alt+E for the editor.",
                ),
            ],
        ),
    ]


chat = ui.Chat(
    reply,
    title="My assistant",
    theme="ocean",
    voice=ui.VoiceInput(
        handler=handle_voice_note,
    ),
    attachments=ui.AttachmentInput(handler=handle_attachments),
    suggested_prompts=[
        ui.SuggestedPrompt(
            "Explore available courses",
            "What courses are currently available?",
        ),
        ui.SuggestedPrompt(
            "Learn about AI agents",
            "How do AI agents work?",
        ),
        ui.SuggestedPrompt(
            "Register for a course",
            "I want to register for a course.",
        ),
        ui.SuggestedPrompt(
            "Contact the team",
            "I want to contact the team.",
        ),
    ],
    slash_commands=[
        ui.SlashCommand("/register", "Open the course registration form"),
        ui.SlashCommand("/help", "Explain the available demonstration commands"),
        ui.SlashCommand("/file", "Request a temporary demonstration file"),
    ],
    connectors=ui.Connectors(
        [
            ui.Connector(
                "calendar",
                "Academy calendar",
                "View upcoming lessons and course events.",
                icon="calendar",
                status_endpoint="/connectors/calendar/status",
                connect_url="/connectors/calendar/connect",
                disconnect_endpoint="/connectors/calendar/disconnect",
                capabilities=[
                    ui.ConnectorCapability(
                        "view_events",
                        "View course events",
                    )
                ],
            ),
            ui.Connector(
                "drive",
                "Course drive",
                "Find approved course files and learning resources.",
                icon="drive",
                status_endpoint="/connectors/drive/status",
                connect_url="/connectors/drive/connect",
                disconnect_endpoint="/connectors/drive/disconnect",
                capabilities=[
                    ui.ConnectorCapability(
                        "find_resources",
                        "Find course resources",
                    )
                ],
            ),
        ]
    ),
    conversation_history=ui.ConversationHistory(load_conversations),
    shortcuts=ui.Shortcuts(
        focus_composer="Alt+E",
        focus_history="Alt+1",
        focus_messages="Alt+2",
        toggle_recording="Alt+R",
        copy_last_message="Control+Shift+C",
        next_theme="Alt+T",
    ),
)

chat.app.router.routes[-1:-1] = [
    Route(
        "/connectors/{connector_id:str}/status",
        connector_status,
        methods=["GET"],
    ),
    Route(
        "/connectors/{connector_id:str}/connect",
        connect_connector,
        methods=["GET"],
    ),
    Route(
        "/connectors/{connector_id:str}/disconnect",
        disconnect_connector,
        methods=["POST"],
    ),
]

if __name__ == "__main__":
    chat.launch()

