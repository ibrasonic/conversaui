import conversaui as ui


def reply(message, history):
    return f"You said: {message}"


def handle_voice_note(upload, history):
    del history
    return ui.VoiceNote(
        upload.content,
        content_type=upload.content_type,
        transcript=f"Echoed a {len(upload.content)} byte voice note",
        label="Assistant voice reply",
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
    voice=ui.VoiceInput(handler=handle_voice_note),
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

