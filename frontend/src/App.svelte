<script lang="ts">
  import { tick } from "svelte";
  import { onDestroy, onMount } from "svelte";
  import {
    AudioLines,
    Bot,
    Check,
    CircleCheck,
    CircleStop,
    Copy,
    History,
    LoaderCircle,
    MessageSquareText,
    MessagesSquare,
    Mic,
    Palette,
    Send,
    Square,
    TriangleAlert,
    UserRound,
    Volume2,
    VolumeX,
  } from "@lucide/svelte";

  import {
    getConfig,
    getConversations,
    streamChat,
    streamVoiceNote,
  } from "./lib/api";
  import { VoiceRecorder } from "./lib/recorder";
  import { describeShortcut, matchesShortcut } from "./lib/shortcuts";
  import { SoundPlayer } from "./lib/sound";
  import type {
    AppConfig,
    ChatMessage,
    Conversation,
    StreamEvent,
  } from "./lib/types";

  const defaultConfig: AppConfig = {
    title: "ConversaUI",
    description: "",
    theme: "professional",
    themeTokens: {},
    themes: ["professional"],
    showThemePicker: true,
    showCopyButton: true,
    logo: null,
    sounds: {},
    voice: { enabled: false },
    conversationHistory: { enabled: false },
    labels: {
      conversation: "Conversation",
      conversationHistory: "Chat history",
      openConversation: "Open conversation",
      emptyTitle: "Start a conversation",
      emptyDescription:
        "Type a message below. Your conversation will appear here.",
      message: "Message",
      placeholder: "Type your message",
      send: "Send message",
      stopResponse: "Stop response",
      startRecording: "Start voice recording",
      stopRecording: "Stop voice recording",
      recording: "Recording",
      sendingVoiceNote: "Sending voice note",
      voiceNote: "Voice note",
      muteSounds: "Mute sounds",
      enableSounds: "Enable sounds",
      copyMessage: "Copy message",
      copied: "Message copied.",
      userName: "You",
      composerHelp:
        "Press Enter to send. Press Shift and Enter for a new line.",
    },
    shortcuts: {
      sendMessage: "Enter",
      stopResponse: "Escape",
      focusHistory: "Alt+1",
      focusMessages: "Alt+2",
      focusComposer: "Alt+E",
      toggleRecording: null,
      toggleSounds: null,
      copyLastMessage: null,
      nextTheme: null,
    },
  };

  let config = $state(defaultConfig);
  let selectedTheme = $state(defaultConfig.theme);
  let messages = $state<ChatMessage[]>([]);
  let conversations = $state<Conversation[]>([]);
  let activeConversationId = $state<string>();
  let activeMessageIndex = $state(-1);
  let draft = $state("");
  let streamingText = $state("");
  let status = $state("");
  let announcement = $state("");
  let errorMessage = $state("");
  let generating = $state(false);
  let muted = $state(false);
  let recording = $state(false);
  let recordingSeconds = $state(0);
  let copiedMessageId = $state<string>();
  let composer = $state<HTMLTextAreaElement>();
  let historySelect = $state<HTMLSelectElement>();
  let transcript = $state<HTMLElement>();
  let controller = $state<AbortController>();
  let sounds = $state<SoundPlayer>();
  let recordingTimer: ReturnType<typeof setInterval> | undefined;
  let announcementTimer: ReturnType<typeof setTimeout> | undefined;
  const voiceRecorder = new VoiceRecorder();
  const voiceUrls = new Set<string>();

  onMount(async () => {
    try {
      config = await getConfig();
      selectedTheme = config.theme;
      sounds = new SoundPlayer(config.sounds);
      if (config.conversationHistory.enabled) {
        conversations = await getConversations();
      }
      window.addEventListener("keydown", globalShortcut, true);
    } catch (error) {
      errorMessage = readableError(error);
      status = `Unable to load the assistant: ${errorMessage}`;
    }
  });

  onDestroy(() => {
    clearRecordingTimer();
    if (announcementTimer) clearTimeout(announcementTimer);
    voiceRecorder.cancel();
    controller?.abort();
    window.removeEventListener("keydown", globalShortcut, true);
    voiceUrls.forEach((url) => URL.revokeObjectURL(url));
  });

  async function submit(): Promise<void> {
    const text = draft.trim();
    if (!text || generating) return;

    const history = messages.map(({ role, content }) => ({ role, content }));
    messages.push({
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      kind: "text",
    });
    activeMessageIndex = messages.length - 1;
    announceMessage(`${config.labels.userName}: ${text}`);
    draft = "";
    sounds?.play("sent");
    await focusComposer();
    await receiveResponse(
      (signal, onEvent) => streamChat(text, history, signal, onEvent),
      isNearBottom(),
      "Assistant is responding.",
    );
  }

  async function receiveResponse(
    request: (
      signal: AbortSignal,
      onEvent: (event: StreamEvent) => void,
    ) => Promise<void>,
    shouldScroll: boolean,
    initialStatus: string,
  ): Promise<boolean> {
    streamingText = "";
    errorMessage = "";
    generating = true;
    status = initialStatus;
    controller = new AbortController();
    let runError = "";
    const audioAnnouncements: string[] = [];

    try {
      await request(controller.signal, (event) => {
        const audioAnnouncement = handleEvent(event);
        if (audioAnnouncement) audioAnnouncements.push(audioAnnouncement);
        if (event.type === "run_error") {
          runError =
            event.data.message ??
            "The assistant could not complete the response.";
        }
      });
      if (runError) throw new Error(runError);
      const completedText = streamingText.trim();
      if (completedText) {
        messages.push({
          id: crypto.randomUUID(),
          role: "assistant",
          content: completedText,
          kind: "text",
        });
        activeMessageIndex = messages.length - 1;
      }
      const completedResponse = [completedText, ...audioAnnouncements]
        .filter(Boolean)
        .join(" ");
      if (completedResponse) {
        announceMessage(`${config.title}: ${completedResponse}`);
      }
      streamingText = "";
      status = "Response complete.";
      sounds?.play("received");
      return true;
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        status = "Response stopped.";
      } else {
        errorMessage = readableError(error);
        status = `Error: ${errorMessage}`;
        sounds?.play("error");
      }
      return false;
    } finally {
      generating = false;
      controller = undefined;
      await focusComposer();
      if (shouldScroll) await scrollToLatest();
    }
  }

  function handleEvent(event: StreamEvent): string | undefined {
    if (event.type === "text_delta") {
      streamingText += event.data.text ?? "";
      if (isNearBottom()) void scrollToLatest();
    } else if (event.type === "audio_message" && event.data.url) {
      messages.push({
        id: crypto.randomUUID(),
        role: "assistant",
        content:
          event.data.transcript ?? event.data.label ?? config.labels.voiceNote,
        kind: "voice",
        audioUrl: event.data.url,
        audioLabel: event.data.label ?? config.labels.voiceNote,
        delivery: "sent",
      });
      activeMessageIndex = messages.length - 1;
      if (isNearBottom()) void scrollToLatest();
      return (
        event.data.transcript ?? event.data.label ?? config.labels.voiceNote
      );
    }
    return undefined;
  }

  function stop(): void {
    controller?.abort();
  }

  function toggleMuted(): void {
    muted = !muted;
    sounds?.setMuted(muted);
    status = muted ? "Sound effects muted." : "Sound effects enabled.";
  }

  async function startRecording(): Promise<void> {
    if (!config.voice.enabled || recording || generating) return;

    errorMessage = "";
    status = "Requesting microphone permission.";
    try {
      await voiceRecorder.start(config.voice.mimeTypes ?? []);
      recording = true;
      recordingSeconds = 0;
      sounds?.play("recording_start");
      status = "Recording started.";
      recordingTimer = setInterval(() => {
        recordingSeconds += 1;
        if (recordingSeconds >= (config.voice.maxSeconds ?? 120)) {
          void stopRecording();
        }
      }, 1000);
    } catch (error) {
      errorMessage = readableError(error);
      status = `Unable to start recording: ${errorMessage}`;
      sounds?.play("error");
    }
  }

  async function stopRecording(): Promise<void> {
    if (!recording || !config.voice.endpoint) return;

    const shouldScroll = isNearBottom();
    const durationSeconds = recordingSeconds;
    recording = false;
    clearRecordingTimer();
    sounds?.play("recording_stop");
    status = "Recording stopped. Sending voice note.";

    try {
      const blob = await voiceRecorder.stop();
      const audioUrl = URL.createObjectURL(blob);
      voiceUrls.add(audioUrl);
      const history = messages.map(({ role, content }) => ({ role, content }));
      const voiceMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: "user",
        content: config.labels.voiceNote,
        kind: "voice",
        audioUrl,
        audioLabel: config.labels.voiceNote,
        durationSeconds,
        delivery: "sending",
      };
      messages.push(voiceMessage);
      activeMessageIndex = messages.length - 1;
      announceMessage(`${config.labels.userName}: ${config.labels.voiceNote}`);
      const succeeded = await receiveResponse(
        (signal, onEvent) =>
          streamVoiceNote(
            config.voice.endpoint!,
            blob,
            history,
            signal,
            onEvent,
          ),
        shouldScroll,
        config.labels.sendingVoiceNote,
      );
      const messageIndex = messages.findIndex(
        (message) => message.id === voiceMessage.id,
      );
      if (messageIndex >= 0) {
        messages[messageIndex] = {
          ...messages[messageIndex]!,
          delivery: succeeded ? "sent" : "error",
        };
      }
    } catch (error) {
      errorMessage = readableError(error);
      status = `Voice note failed: ${errorMessage}`;
      sounds?.play("error");
    }
  }

  async function copyMessage(message: ChatMessage): Promise<void> {
    try {
      await navigator.clipboard.writeText(message.content);
      copiedMessageId = message.id;
      status = config.labels.copied;
      setTimeout(() => {
        if (copiedMessageId === message.id) copiedMessageId = undefined;
      }, 1500);
    } catch (error) {
      errorMessage = `Copy failed: ${readableError(error)}`;
      status = errorMessage;
    }
  }

  function keydown(event: KeyboardEvent): void {
    if (
      !event.isComposing &&
      matchesShortcut(event, config.shortcuts.sendMessage)
    ) {
      event.preventDefault();
      if (!generating) void submit();
    }
  }

  function globalShortcut(event: KeyboardEvent): void {
    if (event.defaultPrevented || event.isComposing || event.repeat) return;

    if (matchesShortcut(event, config.shortcuts.stopResponse) && generating) {
      event.preventDefault();
      stop();
    } else if (
      matchesShortcut(event, config.shortcuts.focusHistory) &&
      conversations.length
    ) {
      event.preventDefault();
      void focusHistory();
    } else if (matchesShortcut(event, config.shortcuts.focusMessages)) {
      event.preventDefault();
      void focusMessages();
    } else if (matchesShortcut(event, config.shortcuts.focusComposer)) {
      event.preventDefault();
      void focusComposer();
    } else if (matchesShortcut(event, config.shortcuts.toggleRecording)) {
      event.preventDefault();
      void (recording ? stopRecording() : startRecording());
    } else if (matchesShortcut(event, config.shortcuts.toggleSounds)) {
      event.preventDefault();
      toggleMuted();
    } else if (matchesShortcut(event, config.shortcuts.copyLastMessage)) {
      const lastTextMessage = messages.findLast(
        (message) => message.kind !== "voice",
      );
      if (lastTextMessage) {
        event.preventDefault();
        void copyMessage(lastTextMessage);
      }
    } else if (matchesShortcut(event, config.shortcuts.nextTheme)) {
      event.preventDefault();
      const current = config.themes.indexOf(selectedTheme);
      selectedTheme =
        config.themes[(current + 1) % config.themes.length] ?? selectedTheme;
      status = `Theme changed to ${selectedTheme.replace("-", " ")}.`;
    }
  }

  function isNearBottom(): boolean {
    if (!transcript) return true;
    return (
      transcript.scrollHeight - transcript.scrollTop - transcript.clientHeight <
      80
    );
  }

  async function scrollToLatest(): Promise<void> {
    await tick();
    transcript?.scrollTo({ top: transcript.scrollHeight, behavior: "smooth" });
  }

  async function focusComposer(): Promise<void> {
    await tick();
    composer?.focus();
  }

  async function focusHistory(): Promise<void> {
    if (!conversations.length) return;
    await tick();
    historySelect?.focus();
  }

  function historyKeydown(event: KeyboardEvent): void {
    if (event.key === "Enter" && activeConversationId) {
      event.preventDefault();
      void focusComposer();
    }
  }

  function selectConversation(event: Event): void {
    const conversation = conversations.find(
      (item) => item.id === (event.currentTarget as HTMLSelectElement).value,
    );
    if (conversation) openConversation(conversation);
  }

  function openConversation(conversation: Conversation): void {
    controller?.abort();
    activeConversationId = conversation.id;
    messages = conversation.messages.map((message) => ({
      id: crypto.randomUUID(),
      role: message.role,
      content: message.content,
      kind: "text",
    }));
    activeMessageIndex = messages.length - 1;
    streamingText = "";
    errorMessage = "";
    status = `Opened ${conversation.title}.`;
  }

  async function focusMessages(): Promise<void> {
    if (!messages.length) {
      await tick();
      transcript?.focus();
      return;
    }
    const index =
      activeMessageIndex >= 0 ? activeMessageIndex : messages.length - 1;
    await focusMessageAt(index);
  }

  async function focusMessageAt(index: number): Promise<void> {
    if (!messages.length) return;
    activeMessageIndex = Math.max(0, Math.min(index, messages.length - 1));
    await tick();
    transcript
      ?.querySelector<HTMLElement>(
        `[data-message-index="${activeMessageIndex}"]`,
      )
      ?.focus();
  }

  async function messageKeydown(
    event: KeyboardEvent,
    index: number,
    message: ChatMessage,
  ): Promise<void> {
    if (event.key === "ArrowUp") {
      event.preventDefault();
      await focusMessageAt(index - 1);
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      await focusMessageAt(index + 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      await focusMessageAt(0);
    } else if (event.key === "End") {
      event.preventDefault();
      await focusMessageAt(messages.length - 1);
    } else if (
      message.kind === "voice" &&
      (event.key === "Enter" || event.key === " ")
    ) {
      event.preventDefault();
      const audio = (event.currentTarget as HTMLElement).querySelector("audio");
      if (!audio) return;
      if (audio.paused) {
        await audio.play();
      } else {
        audio.pause();
      }
    }
  }

  function clearRecordingTimer(): void {
    if (recordingTimer) clearInterval(recordingTimer);
    recordingTimer = undefined;
  }

  function readableError(error: unknown): string {
    return error instanceof Error
      ? error.message
      : "An unexpected error occurred.";
  }

  function announceMessage(message: string): void {
    if (announcementTimer) clearTimeout(announcementTimer);
    announcement = "";
    void tick().then(() => {
      announcement = message;
      announcementTimer = setTimeout(() => {
        if (announcement === message) announcement = "";
        announcementTimer = undefined;
      }, 1000);
    });
  }
</script>

<svelte:head>
  <title>{config.title}</title>
  <meta
    name="description"
    content={config.description || `${config.title} conversational assistant`}
  />
</svelte:head>

<div
  class="app-shell"
  data-theme={selectedTheme}
  style={Object.entries(config.themeTokens)
    .map(([name, value]) => `${name}: ${value}`)
    .join("; ")}
>
  <a class="skip-link" href="#message-composer">Skip to message box</a>

  <header class="app-header">
    <div class="brand">
      {#if config.logo}
        <img class="brand-logo" src={config.logo} alt="" />
      {:else}
        <div class="brand-mark" aria-hidden="true">
          <Bot size={27} strokeWidth={2.25} />
        </div>
      {/if}
      <div>
        <h1>{config.title}</h1>
        {#if config.description}
          <p>{config.description}</p>
        {/if}
      </div>
    </div>

    <div class="header-actions">
      {#if config.showThemePicker}
        <label class="theme-control">
          <span class="control-label">
            <Palette aria-hidden="true" size={16} />
            Theme
          </span>
          <select
            bind:value={selectedTheme}
            aria-describedby={describeShortcut(config.shortcuts.nextTheme)
              ? "theme-shortcut-help"
              : undefined}
          >
            {#each config.themes as theme}
              <option value={theme}>{theme.replace("-", " ")}</option>
            {/each}
          </select>
        </label>
      {/if}

      {#if Object.keys(config.sounds).length}
        <button
          class="icon-button"
          type="button"
          aria-describedby={describeShortcut(config.shortcuts.toggleSounds)
            ? "sounds-shortcut-help"
            : undefined}
          onclick={toggleMuted}
        >
          {#if muted}
            <VolumeX aria-hidden="true" size={20} />
            <span>{config.labels.enableSounds}</span>
          {:else}
            <Volume2 aria-hidden="true" size={20} />
            <span>{config.labels.muteSounds}</span>
          {/if}
        </button>
      {/if}
    </div>
  </header>

  <main class="chat-panel">
    <div class="chat-workspace">
      {#if conversations.length}
        <div class="history-picker">
          <label for="conversation-history">
            <History aria-hidden="true" size={18} />
            {config.labels.conversationHistory}
          </label>
          <select
            id="conversation-history"
            bind:this={historySelect}
            bind:value={activeConversationId}
            aria-describedby={describeShortcut(config.shortcuts.focusHistory)
              ? "history-shortcut-help"
              : undefined}
            onchange={selectConversation}
            onkeydown={historyKeydown}
          >
            <option value="" disabled>{config.labels.openConversation}</option>
            {#each conversations as conversation (conversation.id)}
              <option value={conversation.id}>
                {conversation.title} ({conversation.messages.length} messages)
              </option>
            {/each}
          </select>
        </div>
      {/if}

      <div
        class="transcript"
        bind:this={transcript}
        role={messages.length ? "list" : "region"}
        tabindex="-1"
        aria-label={config.labels.conversation}
        aria-live="off"
        aria-describedby={describeShortcut(config.shortcuts.focusMessages)
          ? "messages-shortcut-help"
          : undefined}
      >
        {#if messages.length === 0 && !streamingText}
          <div class="empty-state">
            <div class="empty-state-icon" aria-hidden="true">
              <MessagesSquare size={34} strokeWidth={1.8} />
            </div>
            <h2>{config.labels.emptyTitle}</h2>
            <p>{config.labels.emptyDescription}</p>
          </div>
        {/if}

        {#each messages as message, index (message.id)}
          <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions (Roving focus is required while nested controls remain independently operable.) -->
          <article
            class:message-user={message.role === "user"}
            class="message"
            role="listitem"
            tabindex={index === activeMessageIndex ? 0 : -1}
            data-message-index={index}
            aria-label={`${
              message.role === "user" ? config.labels.userName : config.title
            }: ${message.content}`}
            onfocus={() => {
              activeMessageIndex = index;
            }}
            onkeydown={(event) => void messageKeydown(event, index, message)}
          >
            <header class="message-header">
              <div class="message-author">
                <span class="message-avatar" aria-hidden="true">
                  {#if message.role === "user"}
                    <UserRound size={15} strokeWidth={2.2} />
                  {:else}
                    <Bot size={15} strokeWidth={2.2} />
                  {/if}
                </span>
                <h2>
                  {message.role === "user"
                    ? config.labels.userName
                    : config.title}
                </h2>
              </div>
              {#if config.showCopyButton && message.kind !== "voice"}
                <button
                  class="copy-button"
                  type="button"
                  aria-label={config.labels.copyMessage}
                  title={config.labels.copyMessage}
                  onclick={() => void copyMessage(message)}
                >
                  {#if copiedMessageId === message.id}
                    <Check aria-hidden="true" size={16} />
                    <span>Copied</span>
                  {:else}
                    <Copy aria-hidden="true" size={16} />
                    <span>Copy</span>
                  {/if}
                </button>
              {/if}
            </header>
            {#if message.kind === "voice" && message.audioUrl}
              <div class="voice-note">
                <span class="voice-note-icon" aria-hidden="true">
                  <AudioLines size={20} strokeWidth={2.2} />
                </span>
                <audio
                  controls
                  preload="metadata"
                  src={message.audioUrl}
                  aria-label={`${message.audioLabel ?? message.content} from ${
                    message.role === "user"
                      ? config.labels.userName
                      : config.title
                  }`}
                ></audio>
                {#if message.durationSeconds !== undefined}
                  <span class="voice-duration">{message.durationSeconds}s</span>
                {/if}
                {#if message.delivery === "sending"}
                  <span class="delivery-status">
                    <LoaderCircle
                      class="status-spinner"
                      aria-hidden="true"
                      size={14}
                    />
                    {config.labels.sendingVoiceNote}
                  </span>
                {:else if message.delivery === "error"}
                  <span class="delivery-status delivery-error">
                    <TriangleAlert aria-hidden="true" size={14} />
                    Failed to send
                  </span>
                {:else}
                  <span class="delivery-status">
                    <CircleCheck aria-hidden="true" size={14} />
                    Sent
                  </span>
                {/if}
              </div>
            {:else}
              <p>{message.content}</p>
            {/if}
          </article>
        {/each}

        {#if streamingText}
          <article class="message message-streaming" aria-hidden="true">
            <div class="message-author">
              <span class="message-avatar">
                <Bot size={15} strokeWidth={2.2} />
              </span>
              <h2>{config.title}</h2>
            </div>
            <p>{streamingText}<span class="cursor"></span></p>
          </article>
        {/if}
      </div>
    </div>

    {#if errorMessage}
      <div class="error-banner" role="alert">
        <TriangleAlert aria-hidden="true" size={20} />
        <div>
          <strong>Something went wrong.</strong>
          <span>{errorMessage}</span>
        </div>
      </div>
    {/if}

    <form
      class="composer"
      id="message-composer"
      onsubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
    >
      <label for="message">
        <MessageSquareText aria-hidden="true" size={18} />
        {config.labels.message}
      </label>
      <div class="composer-row">
        <textarea
          id="message"
          bind:this={composer}
          bind:value={draft}
          onkeydown={keydown}
          rows="1"
          placeholder={config.labels.placeholder}
          aria-describedby={describeShortcut(config.shortcuts.focusComposer)
            ? "composer-help composer-shortcut-help"
            : "composer-help"}></textarea>

        {#if config.voice.enabled}
          {#if recording}
            <button
              class="voice-button recording-button"
              type="button"
              aria-pressed="true"
              aria-describedby={describeShortcut(
                config.shortcuts.toggleRecording,
              )
                ? "recording-shortcut-help"
                : undefined}
              onclick={() => void stopRecording()}
            >
              <CircleStop aria-hidden="true" size={19} />
              <span>{config.labels.stopRecording}</span>
              <span class="recording-time" aria-hidden="true">
                {recordingSeconds}s
              </span>
            </button>
          {:else}
            <button
              class="voice-button"
              type="button"
              disabled={generating}
              aria-label={config.labels.startRecording}
              aria-describedby={describeShortcut(
                config.shortcuts.toggleRecording,
              )
                ? "recording-shortcut-help"
                : undefined}
              onclick={() => void startRecording()}
            >
              <Mic aria-hidden="true" size={19} />
              <span>{config.labels.startRecording}</span>
            </button>
          {/if}
        {/if}

        {#if generating}
          <button
            class="primary-button stop-button"
            type="button"
            aria-describedby={describeShortcut(config.shortcuts.stopResponse)
              ? "stop-shortcut-help"
              : undefined}
            onclick={stop}
          >
            <Square aria-hidden="true" size={18} />
            <span>{config.labels.stopResponse}</span>
          </button>
        {:else}
          <button
            class="primary-button"
            type="submit"
            aria-describedby={describeShortcut(config.shortcuts.sendMessage)
              ? "send-shortcut-help"
              : undefined}
          >
            <Send aria-hidden="true" size={18} />
            <span>{config.labels.send}</span>
          </button>
        {/if}
      </div>
      <p id="composer-help" hidden>{config.labels.composerHelp}</p>
    </form>

    <div hidden>
      {#if describeShortcut(config.shortcuts.focusHistory)}
        <span id="history-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.focusHistory)}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.focusMessages)}
        <span id="messages-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.focusMessages)}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.focusComposer)}
        <span id="composer-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.focusComposer)}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.toggleRecording)}
        <span id="recording-shortcut-help">
          Keyboard shortcut: {describeShortcut(
            config.shortcuts.toggleRecording,
          )}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.stopResponse)}
        <span id="stop-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.stopResponse)}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.sendMessage)}
        <span id="send-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.sendMessage)}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.nextTheme)}
        <span id="theme-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.nextTheme)}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.toggleSounds)}
        <span id="sounds-shortcut-help">
          Keyboard shortcut: {describeShortcut(config.shortcuts.toggleSounds)}.
        </span>
      {/if}
    </div>
  </main>

  <div class="sr-only" aria-hidden="true" data-ui-status>
    {status}
  </div>
  <div class="sr-only" role="status" aria-live="polite" aria-atomic="true">
    {announcement}
  </div>
</div>
