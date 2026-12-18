import { afterEach, describe, expect, it, vi } from "vitest";

import { disconnectConnector, getConnectorStatus, streamChat } from "./api";
import type { StreamEvent } from "./types";

describe("streamChat", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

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
  });
});

describe("connector lifecycle responses", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("accepts a bounded known connector status", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        Response.json({
          state: "connected",
          accountLabel: "i***@example.com",
        }),
      ),
    );

    await expect(
      getConnectorStatus("/connectors/gmail/status"),
    ).resolves.toEqual({
      state: "connected",
      accountLabel: "i***@example.com",
    });
  });

  it("rejects unknown status values", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(Response.json({ state: "secret_state" })),
    );

    await expect(
      getConnectorStatus("/connectors/gmail/status"),
    ).rejects.toThrow("unknown state");
  });

  it("requires disconnect responses to confirm disconnection", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(Response.json({ state: "connected" })),
    );

    await expect(
      disconnectConnector("/connectors/gmail/disconnect"),
    ).rejects.toThrow("did not confirm disconnection");
  });
});
