import asyncio

import conversaui as ui


async def reply(message, history):
    for word in f"Streaming a response to: {message}".split():
        yield f"{word} "
        await asyncio.sleep(0.1)


ui.Chat(reply, title="Streaming assistant", theme="midnight").launch()

