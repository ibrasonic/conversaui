import type {
  AppConfig,
  Conversation,
  ConnectorStatus,
  HistoryMessage,
  StreamEvent,
  FormValue,
} from "./types";

const connectorStates = new Set([
  "available",
  "connected",
  "disconnected",
  "reconnect_required",
]);

export class FormValidationError extends Error {
  readonly fieldErrors: Record<string, string>;

  constructor(message: string, fieldErrors: Record<string, string>) {
    super(message);
    this.name = "FormValidationError";
    this.fieldErrors = fieldErrors;
  }
}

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

export async function getConnectorStatus(
  endpoint: string,
): Promise<ConnectorStatus> {
  const response = await fetch(endpoint, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Connector status request failed with ${response.status}.`);
  }
  return parseConnectorStatus(await response.json());
}

export async function disconnectConnector(
  endpoint: string,
): Promise<ConnectorStatus> {
  const response = await fetch(endpoint, {
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: "{}",
  });
  if (!response.ok) {
    throw new Error(
      `Connector disconnect request failed with ${response.status}.`,
    );
  }
  const status = parseConnectorStatus(await response.json());
  if (status.state !== "disconnected") {
    throw new Error(
      "Connector disconnect response did not confirm disconnection.",
    );
  }
  return status;
}

export function navigateToConnector(url: string): void {
  const destination = new URL(url, window.location.href);
  if (
    !["http:", "https:"].includes(destination.protocol) ||
    destination.username ||
    destination.password ||
    destination.hash
  ) {
    throw new Error("Connector navigation URL is not safe.");
  }
  window.location.assign(destination.href);
}

function parseConnectorStatus(value: unknown): ConnectorStatus {
  if (!value || typeof value !== "object") {
    throw new Error("Connector status response must be an object.");
  }
  const record = value as Record<string, unknown>;
  if (typeof record.state !== "string" || !connectorStates.has(record.state)) {
    throw new Error("Connector status response has an unknown state.");
  }
  if (
    record.accountLabel !== undefined &&
    (typeof record.accountLabel !== "string" ||
      !record.accountLabel.trim() ||
      record.accountLabel.length > 200)
  ) {
    throw new Error("Connector account label is invalid.");
  }
  return {
    state: record.state as ConnectorStatus["state"],
    ...(typeof record.accountLabel === "string"
      ? { accountLabel: record.accountLabel }
      : {}),
  };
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

export async function streamFormSubmission(
  formId: string,
  values: Record<string, FormValue>,
  signal: AbortSignal,
  onEvent: (event: StreamEvent) => void,
  onAccepted: () => void,
): Promise<void> {
  const response = await fetch(
    `/api/forms/${encodeURIComponent(formId)}/submit`,
    {
      method: "POST",
      headers: {
        Accept: "text/event-stream",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ values }),
      signal,
    },
  );
  if (response.status === 422) {
    const body = (await response.json()) as {
      error?: string;
      fieldErrors?: Record<string, string>;
    };
    if (body.fieldErrors) {
      throw new FormValidationError(
        body.error ?? "Review the highlighted fields.",
        body.fieldErrors,
      );
    }
    throw new Error(body.error ?? "The form submission is invalid.");
  }
  if (response.ok) onAccepted();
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
