import conversaui as ui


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
    if message == "Register for a course":
        return registration_form
    if message == "Send a file":
        return ui.ChatFile(
            b"Temporary assistant file",
            filename="assistant-note.txt",
            content_type="text/plain",
            label="Assistant note",
        )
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


ui.Chat(
    reply,
    title="My assistant",
    theme="ocean",
    voice=ui.VoiceInput(
        handler=handle_voice_note,
    ),
    attachments=ui.AttachmentInput(handler=handle_attachments),
    conversation_history=ui.ConversationHistory(load_conversations),
    shortcuts=ui.Shortcuts(
        focus_composer="Alt+E",
        focus_history="Alt+1",
        focus_messages="Alt+2",
        toggle_recording="Alt+R",
        copy_last_message="Control+Shift+C",
        next_theme="Alt+T",
    ),
).launch()

