import conversaui as ui


def reply(message, history):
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

