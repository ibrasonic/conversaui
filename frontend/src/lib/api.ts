import type {
  AppConfig,
  Conversation,
  HistoryMessage,
  StreamEvent,
} from "./types";

export async function getConfig(): Promise<AppConfig> {
  const response = await fetch("/api/config");
  if (!response.ok) {
    throw new Error(
      `Configuration request failed with status ${response.status}.`,
    );
  }
  return response.json() as Promise<AppConfig>;
}

export async function getConversations(): Promise<Conversation[]> {
  const response = await fetch("/api/conversations");
  if (!response.ok) {
    const body = (await response.json()) as { error?: string };
    throw new Error(
      body.error ??
        `Conversation history request failed with status ${response.status}.`,
    );
  }
  return response.json() as Promise<Conversation[]>;
}

export async function streamChat(
  message: string,
  history: HistoryMessage[],
  signal: AbortSignal,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: {
      Accept: "text/event-stream",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ message, history }),
    signal,
  });
  await consumeEventStream(response, onEvent);
}

export async function streamVoiceNote(
  endpoint: string,
  recording: Blob,
  history: HistoryMessage[],
  signal: AbortSignal,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const extension = recording.type.includes("mp4") ? "m4a" : "webm";
  const form = new FormData();
  form.append("audio", recording, `voice-note.${extension}`);
  form.append("history", JSON.stringify(history));

  const response = await fetch(endpoint, {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    body: form,
    signal,
  });
  await consumeEventStream(response, onEvent);
}

export async function streamAttachments(
  endpoint: string,
  message: string,
  attachments: File[],
  history: HistoryMessage[],
  signal: AbortSignal,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const form = new FormData();
  form.append("message", message);
  form.append("history", JSON.stringify(history));
  for (const attachment of attachments) {
    form.append("attachments", attachment, attachment.name);
  }

  const response = await fetch(endpoint, {
    method: "POST",
    headers: { Accept: "text/event-stream" },
    body: form,
    signal,
  });
  await consumeEventStream(response, onEvent);
}

async function consumeEventStream(
  response: Response,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  if (!response.ok) {
    const body = (await response.json()) as { error?: string };
    throw new Error(
      body.error ?? `Request failed with status ${response.status}.`,
    );
  }
  if (!response.body) {
    throw new Error("Response did not contain a readable event stream.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      const data = frame
        .split("\n")
        .filter((line) => line.startsWith("data: "))
        .map((line) => line.slice(6))
        .join("\n");
      if (data) onEvent(JSON.parse(data) as StreamEvent);
    }

    if (done) break;
  }
}
