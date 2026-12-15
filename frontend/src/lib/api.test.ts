import { describe, expect, it, vi } from "vitest";

import { streamChat } from "./api";
import type { StreamEvent } from "./types";

describe("streamChat", () => {
  it("parses split server-sent event chunks", async () => {
    const encoder = new TextEncoder();
    const body = new ReadableStream({
      start(controller) {
        controller.enqueue(
          encoder.encode('event: text_delta\ndata: {"type":"text_delta",'),
        );
        controller.enqueue(
          encoder.encode(
            '"run_id":"1","protocol_version":"0.1","data":{"text":"Hello"}}\n\n',
          ),
        );
        controller.close();
      },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(body, {
          status: 200,
          headers: { "Content-Type": "text/event-stream" },
        }),
      ),
    );
    const events: StreamEvent[] = [];

    await streamChat("Hello", [], new AbortController().signal, (event) => {
      events.push(event);
    });

    expect(events).toHaveLength(1);
    expect(events[0]?.data.text).toBe("Hello");
    vi.unstubAllGlobals();
  });
});
