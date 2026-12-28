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
    FileText,
    History,
    Image,
    LoaderCircle,
    MessageSquareText,
    MessagesSquare,
    Mic,
    Palette,
    Paperclip,
    Pause,
    Play,
    Plug,
    Send,
    Square,
    Trash2,
    TriangleAlert,
    UserRound,
    Volume2,
    VolumeX,
    X,
  } from "@lucide/svelte";

  import FileAttachment from "./lib/FileAttachment.svelte";
  import ConnectorManager from "./lib/ConnectorManager.svelte";
  import FormMessage from "./lib/FormMessage.svelte";
  import LinkPreviews from "./lib/LinkPreviews.svelte";
  import MarkdownContent from "./lib/MarkdownContent.svelte";
  import MediaViewer from "./lib/MediaViewer.svelte";
  import {
    getConfig,
    getConversations,
    FormValidationError,
    streamAttachments,
    streamChat,
    streamFormSubmission,
    streamVoiceNote,
  } from "./lib/api";
  import { VoiceRecorder } from "./lib/recorder";
  import { attachmentTypeLabel, formatFileSize } from "./lib/format";
  import { extractLinks, markdownToText } from "./lib/markdown";
  import { describeShortcut, matchesShortcut } from "./lib/shortcuts";
  import {
    filterSlashCommands,
    moveSlashCommandIndex,
  } from "./lib/slashCommands";
  import { SoundPlayer } from "./lib/sound";
  import type {
    AppConfig,
    ChatMessage,
    Conversation,
    FormSubmitResult,
    FormValue,
    MessageAttachment,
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
    showSoundToggle: true,
    logo: null,
    sounds: {},
    voice: { enabled: false },
    attachments: { enabled: false },
    richContent: {
      markdown: true,
      hyperlinks: true,
      linkPreviews: true,
      youtubePreviews: true,
      mediaPreviews: true,
      downloads: true,
      maxLinkPreviews: 3,
      videoSeekSeconds: 5,
    },
    messageInput: {
      maxLength: null,
      showCharacterCount: false,
    },
    connectors: {
      enabled: false,
      providers: [],
    },
    suggestedPrompts: [],
    slashCommands: [],
    conversationHistory: { enabled: false },
    labels: {
      conversation: "Conversation",
      conversationHistory: "Chat history",
      openConversation: "Open conversation",
      emptyTitle: "Start a conversation",
      emptyDescription:
        "Type a message below. Your conversation will appear here.",
      suggestedPrompts: "Suggested prompts",
      suggestedPromptsDescription:
        "Selecting a suggestion sends it immediately.",
      slashCommands: "Available commands",
      slashCommandsDescription:
        "Use Up and Down Arrow to navigate. Press Enter to send the selected command. Press Escape to close.",
      mobileSlashCommandsDescription:
        "Swipe through the available commands, then activate one to send it.",
      slashCommandsHint: "Type slash to browse available commands.",
      message: "Message",
      placeholder: "Type your message",
      send: "Send message",
      stopResponse: "Stop response",
      startRecording: "Start voice recording",
      stopRecording: "Stop voice recording",
      pauseRecording: "Pause recording",
      resumeRecording: "Resume recording",
      discardRecording: "Discard recording",
      sendVoiceNote: "Send voice note",
      recording: "Recording",
      sendingVoiceNote: "Sending voice note",
      voiceNote: "Voice note",
      attachFiles: "Attach files",
      removeAttachment: "Remove attachment",
      selectedAttachments: "Selected attachments",
      sendingAttachments: "Sending attachments",
      attachments: "Attachments",
      previewFile: "Preview file",
      downloadFile: "Download file",
      closePreview: "Close preview",
      openLink: "Open link",
      loadVideo: "Load video",
      externalMediaNotice: "Loading this video shares data with YouTube.",
      muteSounds: "Mute sounds",
      enableSounds: "Enable sounds",
      copyMessage: "Copy message",
      copied: "Message copied.",
      characters: "characters",
      errorTitle: "We're sorry—something went wrong.",
      backendError:
        "We couldn't complete your request right now. The issue has been recorded for the team. Please try again soon.",
      addConnectors: "+ Add connectors",
      connectors: "Connectors",
      availableConnector: "Available connector",
      connectorStatus: "Status",
      connectorCapabilities: "Capabilities",
      confirmationRequired: "Confirmation required",
      connect: "Connect",
      reconnect: "Reconnect",
      manage: "Manage",
      disconnect: "Disconnect",
      cancel: "Cancel",
      tryAgain: "Try again",
      closeConnectors: "Close connectors",
      disconnectConnector: "Disconnect {name}?",
      disconnectWarning:
        "The agent will no longer be able to use this connector until you connect it again.",
      statusAvailable: "Available",
      statusConnected: "Connected",
      statusDisconnected: "Not connected",
      statusReconnectRequired: "Reconnect required",
      statusUnavailable: "Status unavailable",
      statusLoading: "Checking status",
      statusDisconnecting: "Disconnecting",
      userName: "You",
      composerHelp:
        "Press Enter to send. Press Shift and Enter for a new line.",
      mobileComposerHelp: "Enter your message, then activate Send message.",
    },
    shortcuts: {
      sendMessage: "Enter",
      stopResponse: "Escape",
      focusHistory: "Alt+1",
      focusMessages: "Alt+2",
      focusComposer: "Alt+E",
      openAttachments: "Alt+A",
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
  let touchFirst = $state(false);
  let recording = $state(false);
  let recordingLocked = $state(false);
  let recordingPaused = $state(false);
  let recordingSeconds = $state(0);
  let selectedAttachments = $state<File[]>([]);
  let copiedMessageId = $state<string>();
  let activeSlashCommandIndex = $state(0);
  let slashMenuDismissed = $state(false);
  let composer = $state<HTMLTextAreaElement>();
  let attachmentPicker = $state<HTMLInputElement>();
  let historySelect = $state<HTMLSelectElement>();
  let transcript = $state<HTMLElement>();
  let activeMedia = $state<MessageAttachment>();
  let connectorManagerOpen = $state(false);
  let connectedConnectorCount = $state(0);
  let controller = $state<AbortController>();
  let sounds = $state<SoundPlayer>();
  let recordingTimer: ReturnType<typeof setInterval> | undefined;
  let announcementTimer: ReturnType<typeof setTimeout> | undefined;
  let voiceHoldTimer: ReturnType<typeof setTimeout> | undefined;
  let voiceClickResetTimer: ReturnType<typeof setTimeout> | undefined;
  let voiceHoldStart: Promise<void> | undefined;
  let voiceHoldPointerId: number | undefined;
  let voiceHoldActivated = false;
  let voiceHoldLocked = false;
  let voiceHoldStartX = 0;
  let voiceHoldStartY = 0;
  let voiceHoldPending = $state(false);
  let suppressVoiceClick = false;
  const voiceRecorder = new VoiceRecorder();
  const voiceUrls = new Set<string>();
  const fileUrls = new Set<string>();
  const matchingSlashCommands = $derived(
    filterSlashCommands(config.slashCommands, draft),
  );
  const slashMenuOpen = $derived(
    !slashMenuDismissed &&
      !generating &&
      !recording &&
      !selectedAttachments.length &&
      matchingSlashCommands.length > 0,
  );

  onMount(async () => {
    touchFirst = usesTouchKeyboard();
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
    if (voiceHoldTimer) clearTimeout(voiceHoldTimer);
    if (voiceClickResetTimer) clearTimeout(voiceClickResetTimer);
    voiceRecorder.cancel();
    controller?.abort();
    window.removeEventListener("keydown", globalShortcut, true);
    voiceUrls.forEach((url) => URL.revokeObjectURL(url));
    fileUrls.forEach((url) => URL.revokeObjectURL(url));
  });

  async function submit(): Promise<void> {
    const text = draft.trim();
    const attachments = [...selectedAttachments];
    if ((!text && !attachments.length) || generating) return;

    draft = "";
    selectedAttachments = [];
    if (attachmentPicker) attachmentPicker.value = "";
    await sendChatMessage(text, attachments);
  }

  async function submitSuggestedPrompt(prompt: string): Promise<void> {
    if (generating) return;
    await sendChatMessage(prompt, []);
  }

  async function submitSlashCommand(command: string): Promise<void> {
    if (generating) return;
    draft = "";
    slashMenuDismissed = true;
    activeSlashCommandIndex = 0;
    await sendChatMessage(command, []);
  }

  async function sendChatMessage(
    text: string,
    attachments: File[],
  ): Promise<void> {
    if ((!text && !attachments.length) || generating) return;
    const history = historyMessages();
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      kind: "text",
      attachments: attachments.map((file) => {
        const url = URL.createObjectURL(file);
        fileUrls.add(url);
        return {
          name: file.name,
          size: file.size,
          contentType: file.type,
          url,
          downloadUrl: url,
          previewable:
            file.type.startsWith("image/") || file.type.startsWith("video/"),
        };
      }),
      delivery: attachments.length ? "sending" : "sent",
    };
    messages.push(userMessage);
    activeMessageIndex = messages.length - 1;
    announceMessage(
      `${config.labels.userName}: ${messageAccessibleContent(userMessage)}`,
    );
    sounds?.play("sent");
    const focusComposerAfter = !usesTouchKeyboard();
    if (focusComposerAfter) {
      await focusComposer();
    } else {
      await tick();
      transcript?.focus({ preventScroll: true });
    }
    const result = await receiveResponse(
      (signal, onEvent) =>
        attachments.length
          ? streamAttachments(
              config.attachments.endpoint!,
              text,
              attachments,
              history,
              signal,
              onEvent,
            )
          : streamChat(text, history, signal, onEvent),
      isNearBottom(),
      attachments.length
        ? config.labels.sendingAttachments
        : "Assistant is responding.",
      focusComposerAfter,
    );
    if (attachments.length) {
      const messageIndex = messages.findIndex(
        (message) => message.id === userMessage.id,
      );
      if (messageIndex >= 0) {
        messages[messageIndex] = {
          ...messages[messageIndex]!,
          delivery: result.success ? "sent" : "error",
        };
      }
    }
  }

  async function receiveResponse(
    request: (
      signal: AbortSignal,
      onEvent: (event: StreamEvent) => void,
    ) => Promise<void>,
    shouldScroll: boolean,
    initialStatus: string,
    focusComposerAfter = true,
  ): Promise<FormSubmitResult> {
    streamingText = "";
    errorMessage = "";
    generating = true;
    status = initialStatus;
    controller = new AbortController();
    const focusAtRequestStart = document.activeElement;
    let runError = "";
    const audioAnnouncements: string[] = [];

    try {
      await request(controller.signal, (event) => {
        const audioAnnouncement = handleEvent(event);
        if (audioAnnouncement) audioAnnouncements.push(audioAnnouncement);
        if (event.type === "run_error") {
          runError = event.data.message ?? config.labels.backendError;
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
      const completedResponse = [
        completedText ? markdownToText(completedText) : "",
        ...audioAnnouncements,
      ]
        .filter(Boolean)
        .join(" ");
      if (completedResponse) {
        announceMessage(`${config.title}: ${completedResponse}`);
      }
      streamingText = "";
      status = "Response complete.";
      sounds?.play("received");
      return { success: true };
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        status = "Response stopped.";
      } else if (error instanceof FormValidationError) {
        status = error.message;
        return { success: false, fieldErrors: error.fieldErrors };
      } else {
        errorMessage = readableError(error);
        status = `Error: ${errorMessage}`;
        sounds?.play("error");
      }
      return { success: false };
    } finally {
      generating = false;
      controller = undefined;
      if (
        (focusComposerAfter &&
          document.activeElement === focusAtRequestStart) ||
        (focusComposerAfter && document.activeElement === document.body)
      ) {
        await focusComposer();
      }
      if (shouldScroll) await scrollToLatest();
    }
  }

  function handleEvent(event: StreamEvent): string | undefined {
    if (event.type === "text_delta") {
      streamingText += event.data.text ?? "";
      if (isNearBottom()) void scrollToLatest();
    } else if (event.type === "audio_message" && event.data.url) {
      const inputTranscript = event.data.inputTranscript?.trim();
      if (inputTranscript) {
        for (let index = messages.length - 1; index >= 0; index -= 1) {
          const message = messages[index];
          if (message?.role === "user" && message.kind === "voice") {
            messages[index] = { ...message, content: inputTranscript };
            break;
          }
        }
      }
      const messageId = crypto.randomUUID();
      messages.push({
        id: messageId,
        role: "assistant",
        content:
          event.data.transcript ?? event.data.label ?? config.labels.voiceNote,
        kind: "voice",
        audioUrl: event.data.url,
        audioLabel: event.data.label ?? config.labels.voiceNote,
        delivery: "sent",
      });
      activeMessageIndex = messages.length - 1;
      if (config.voice.autoplayResponses) {
        void playVoiceResponse(messageId);
      }
      if (isNearBottom()) void scrollToLatest();
      return (
        event.data.transcript ?? event.data.label ?? config.labels.voiceNote
      );
    } else if (
      event.type === "file_message" &&
      event.data.url &&
      event.data.filename &&
      event.data.contentType &&
      event.data.size !== undefined
    ) {
      const attachment: MessageAttachment = {
        name: event.data.filename,
        size: event.data.size,
        contentType: event.data.contentType,
        url: event.data.url,
        downloadUrl: event.data.downloadUrl,
        previewable: event.data.previewable,
      };
      messages.push({
        id: crypto.randomUUID(),
        role: "assistant",
        content: event.data.label ?? "",
        kind: "text",
        attachments: [attachment],
        delivery: "sent",
      });
      activeMessageIndex = messages.length - 1;
      if (isNearBottom()) void scrollToLatest();
      return event.data.label
        ? `${event.data.label}: ${event.data.filename}`
        : `${config.labels.attachments}: ${event.data.filename}`;
    } else if (
      event.type === "form_message" &&
      event.data.id &&
      event.data.name &&
      event.data.title &&
      event.data.submitLabel &&
      event.data.successMessage &&
      event.data.fields
    ) {
      messages.push({
        id: crypto.randomUUID(),
        role: "assistant",
        content: [event.data.title, event.data.description]
          .filter(Boolean)
          .join(". "),
        kind: "form",
        form: {
          id: event.data.id,
          name: event.data.name,
          title: event.data.title,
          description: event.data.description ?? "",
          submitLabel: event.data.submitLabel,
          successMessage: event.data.successMessage,
          fields: event.data.fields,
        },
        delivery: "sent",
      });
      activeMessageIndex = messages.length - 1;
      if (isNearBottom()) void scrollToLatest();
      return `Form: ${event.data.title}`;
    }
    return undefined;
  }

  async function submitChatForm(
    formId: string,
    values: Record<string, FormValue>,
  ): Promise<FormSubmitResult> {
    let submitted = false;
    const result = await receiveResponse(
      (signal, onEvent) =>
        streamFormSubmission(formId, values, signal, onEvent, () => {
          submitted = true;
        }),
      isNearBottom(),
      "Submitting form.",
      false,
    );
    return { ...result, submitted };
  }

  async function playVoiceResponse(messageId: string): Promise<void> {
    await tick();
    const audio = transcript?.querySelector<HTMLAudioElement>(
      `[data-voice-message-id="${messageId}"]`,
    );
    if (!audio) return;

    try {
      await audio.play();
    } catch (error) {
      if (error instanceof DOMException && error.name === "NotAllowedError") {
        status = "Voice reply ready. Press Play to listen.";
        return;
      }
      errorMessage = readableError(error);
      status = `Unable to play voice reply: ${errorMessage}`;
    }
  }

  function pauseOtherVoiceNotes(current: HTMLAudioElement): void {
    transcript?.querySelectorAll<HTMLAudioElement>("audio").forEach((audio) => {
      if (audio !== current && !audio.paused) audio.pause();
    });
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
    status = "Starting voice recording.";
    try {
      await sounds?.playToEnd("recording_start");
      status = "Requesting microphone permission.";
      await voiceRecorder.start(config.voice.mimeTypes ?? []);
      recording = true;
      recordingLocked = false;
      recordingPaused = false;
      recordingSeconds = 0;
      status = "Recording started.";
      startRecordingTimer();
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
    recordingLocked = false;
    recordingPaused = false;
    clearRecordingTimer();
    status = "Stopping voice recording.";

    try {
      const blob = await voiceRecorder.stop();
      await sounds?.playToEnd("recording_stop");
      status = "Recording stopped. Sending voice note.";
      const audioUrl = URL.createObjectURL(blob);
      voiceUrls.add(audioUrl);
      const history = historyMessages();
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
      const focusComposerAfter = !usesTouchKeyboard();
      if (!focusComposerAfter) {
        await tick();
        transcript?.focus({ preventScroll: true });
      }
      const result = await receiveResponse(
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
        focusComposerAfter,
      );
      const messageIndex = messages.findIndex(
        (message) => message.id === voiceMessage.id,
      );
      if (messageIndex >= 0) {
        messages[messageIndex] = {
          ...messages[messageIndex]!,
          delivery: result.success ? "sent" : "error",
        };
      }
    } catch (error) {
      errorMessage = readableError(error);
      status = `Voice note failed: ${errorMessage}`;
      sounds?.play("error");
    }
  }

  function cancelRecording(): void {
    if (!recording) return;
    recording = false;
    recordingLocked = false;
    recordingPaused = false;
    clearRecordingTimer();
    voiceRecorder.cancel();
    status = "Recording discarded.";
  }

  function pauseRecording(): void {
    if (!recording || recordingPaused) return;
    voiceRecorder.pause();
    recordingPaused = true;
    clearRecordingTimer();
    status = "Recording paused.";
  }

  function resumeRecording(): void {
    if (!recording || !recordingPaused) return;
    voiceRecorder.resume();
    recordingPaused = false;
    startRecordingTimer();
    status = "Recording resumed.";
  }

  function startRecordingTimer(): void {
    clearRecordingTimer();
    recordingTimer = setInterval(() => {
      recordingSeconds += 1;
      if (recordingSeconds >= (config.voice.maxSeconds ?? 120)) {
        void stopRecording();
      }
    }, 1000);
  }

  function usesTouchKeyboard(): boolean {
    return (
      navigator.maxTouchPoints > 0 ||
      window.matchMedia("(pointer: coarse)").matches
    );
  }

  function voicePointerDown(event: PointerEvent): void {
    if (
      event.pointerType === "mouse" ||
      event.button !== 0 ||
      generating ||
      recording
    ) {
      return;
    }
    const target = event.currentTarget;
    if (!(target instanceof HTMLElement)) return;
    event.preventDefault();
    try {
      target.setPointerCapture(event.pointerId);
    } catch (error) {
      if (!(error instanceof DOMException) || error.name !== "NotFoundError") {
        throw error;
      }
    }
    sounds?.unlock();
    voiceHoldPointerId = event.pointerId;
    voiceHoldActivated = false;
    voiceHoldLocked = false;
    voiceHoldStartX = event.clientX;
    voiceHoldStartY = event.clientY;
    voiceHoldPending = true;
    voiceHoldTimer = setTimeout(() => {
      if (voiceHoldPointerId !== event.pointerId) return;
      voiceHoldActivated = true;
      voiceHoldPending = false;
      suppressVoiceClick = true;
      voiceHoldStart = startRecording();
    }, 350);
  }

  async function voicePointerMove(event: PointerEvent): Promise<void> {
    if (
      event.pointerId !== voiceHoldPointerId ||
      !voiceHoldActivated ||
      voiceHoldLocked
    ) {
      return;
    }
    const horizontalDistance = event.clientX - voiceHoldStartX;
    const verticalDistance = event.clientY - voiceHoldStartY;
    if (
      horizontalDistance <= -64 &&
      Math.abs(horizontalDistance) > Math.abs(verticalDistance)
    ) {
      event.preventDefault();
      releaseVoicePointer(event);
      voiceHoldPointerId = undefined;
      voiceHoldPending = false;
      await voiceHoldStart;
      cancelRecording();
      scheduleVoiceClickReset();
      return;
    }
    if (
      verticalDistance <= -64 &&
      Math.abs(verticalDistance) > Math.abs(horizontalDistance)
    ) {
      event.preventDefault();
      voiceHoldLocked = true;
      releaseVoicePointer(event);
      voiceHoldPointerId = undefined;
      await voiceHoldStart;
      if (recording) {
        recordingLocked = true;
        status =
          "Recording locked. Use the controls to pause, discard, or send.";
      }
    }
  }

  async function voicePointerUp(event: PointerEvent): Promise<void> {
    if (event.pointerId !== voiceHoldPointerId) return;
    event.preventDefault();
    releaseVoicePointer(event);
    if (voiceHoldTimer) clearTimeout(voiceHoldTimer);
    voiceHoldPending = false;
    voiceHoldPointerId = undefined;
    if (!voiceHoldActivated) return;
    await voiceHoldStart;
    scheduleVoiceClickReset();
    if (recording) await stopRecording();
  }

  async function voicePointerCancel(event: PointerEvent): Promise<void> {
    if (event.pointerId !== voiceHoldPointerId) return;
    event.preventDefault();
    releaseVoicePointer(event);
    if (voiceHoldTimer) clearTimeout(voiceHoldTimer);
    voiceHoldPending = false;
    voiceHoldPointerId = undefined;
    if (!voiceHoldActivated) return;
    await voiceHoldStart;
    if (!voiceHoldLocked) cancelRecording();
    suppressVoiceClick = false;
  }

  function releaseVoicePointer(event: PointerEvent): void {
    const target = event.currentTarget;
    if (
      target instanceof HTMLElement &&
      target.hasPointerCapture(event.pointerId)
    ) {
      target.releasePointerCapture(event.pointerId);
    }
  }

  function scheduleVoiceClickReset(): void {
    if (voiceClickResetTimer) clearTimeout(voiceClickResetTimer);
    voiceClickResetTimer = setTimeout(() => {
      suppressVoiceClick = false;
    }, 0);
  }

  function voiceButtonClick(): void {
    if (suppressVoiceClick) {
      suppressVoiceClick = false;
      return;
    }
    void (recording ? stopRecording() : startRecording());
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

  function chooseAttachments(event: Event): void {
    const input = event.currentTarget as HTMLInputElement;
    const incoming = Array.from(input.files ?? []);
    input.value = "";
    if (!incoming.length) return;

    const maxFiles = config.attachments.maxFiles ?? 1;
    const maxFileSize = config.attachments.maxFileSize ?? 0;
    const maxTotalSize = config.attachments.maxTotalSize ?? 0;
    const allowedTypes = new Set(config.attachments.mimeTypes ?? []);
    const uniqueFiles = incoming.filter(
      (file) =>
        !selectedAttachments.some(
          (selected) =>
            selected.name === file.name &&
            selected.size === file.size &&
            selected.lastModified === file.lastModified,
        ),
    );
    const nextFiles = [...selectedAttachments, ...uniqueFiles];

    if (nextFiles.length > maxFiles) {
      errorMessage = `You can attach up to ${maxFiles} files.`;
      status = errorMessage;
      return;
    }
    const oversized = nextFiles.find((file) => file.size > maxFileSize);
    if (oversized) {
      errorMessage = `${oversized.name} exceeds the ${formatFileSize(maxFileSize)} file limit.`;
      status = errorMessage;
      return;
    }
    const unsupported = nextFiles.find(
      (file) => !allowedTypes.has(file.type.toLowerCase()),
    );
    if (unsupported) {
      errorMessage = `${unsupported.name} is not a supported attachment type.`;
      status = errorMessage;
      return;
    }
    const totalSize = nextFiles.reduce((total, file) => total + file.size, 0);
    if (totalSize > maxTotalSize) {
      errorMessage = `Selected attachments exceed the ${formatFileSize(maxTotalSize)} combined limit.`;
      status = errorMessage;
      return;
    }

    selectedAttachments = nextFiles;
    errorMessage = "";
    status = `${selectedAttachments.length} ${
      selectedAttachments.length === 1 ? "attachment" : "attachments"
    } selected.`;
  }

  function removeAttachment(index: number): void {
    selectedAttachments = selectedAttachments.filter(
      (_, itemIndex) => itemIndex !== index,
    );
    status = selectedAttachments.length
      ? `${selectedAttachments.length} attachments selected.`
      : "Attachments cleared.";
    void focusComposer();
  }

  function historyMessages() {
    return messages.map((message) => ({
      role: message.role,
      content: messageHistoryContent(message),
    }));
  }

  function messageHistoryContent(message: ChatMessage): string {
    const attachmentNames = message.attachments?.map(({ name }) => name) ?? [];
    return [
      message.content,
      attachmentNames.length
        ? `${config.labels.attachments}: ${attachmentNames.join(", ")}`
        : "",
    ]
      .filter(Boolean)
      .join("\n\n");
  }

  function messageAccessibleContent(message: ChatMessage): string {
    if (message.kind === "voice" && !config.voice.showTranscripts) {
      return config.labels.voiceNote;
    }
    const historyContent = messageHistoryContent(message);
    return config.richContent.markdown
      ? markdownToText(historyContent)
      : historyContent.replace(/\n+/g, " ");
  }

  function attachmentHelp(): string {
    const types = (config.attachments.mimeTypes ?? [])
      .map(attachmentTypeLabel)
      .filter((value, index, values) => values.indexOf(value) === index)
      .join(", ");
    return `Accepted files: ${types}. Maximum ${config.attachments.maxFiles} files, ${formatFileSize(
      config.attachments.maxFileSize ?? 0,
    )} each, and ${formatFileSize(
      config.attachments.maxTotalSize ?? 0,
    )} combined.`;
  }

  function keydown(event: KeyboardEvent): void {
    if (!event.isComposing && slashMenuOpen) {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        activeSlashCommandIndex = moveSlashCommandIndex(
          activeSlashCommandIndex,
          event.key === "ArrowDown" ? 1 : -1,
          matchingSlashCommands.length,
        );
        return;
      }
      if (event.key === "Home" || event.key === "End") {
        event.preventDefault();
        activeSlashCommandIndex =
          event.key === "Home" ? 0 : matchingSlashCommands.length - 1;
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        slashMenuDismissed = true;
        return;
      }
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        const selected = matchingSlashCommands[activeSlashCommandIndex];
        if (selected) void submitSlashCommand(selected.command);
        return;
      }
    }

    if (
      !event.isComposing &&
      matchesShortcut(event, config.shortcuts.sendMessage)
    ) {
      event.preventDefault();
      if (!generating) void submit();
    }
  }

  function updateDraft(event: Event): void {
    const input = event.currentTarget as HTMLTextAreaElement;
    const maxLength = config.messageInput.maxLength;
    slashMenuDismissed = false;
    activeSlashCommandIndex = 0;
    if (maxLength === null) {
      draft = input.value;
      return;
    }

    const characters = [...input.value];
    if (characters.length <= maxLength) {
      draft = input.value;
      return;
    }
    draft = characters.slice(0, maxLength).join("");
    input.value = draft;
    status = `Message limited to ${maxLength} ${config.labels.characters}.`;
  }

  function slashCommandOptionId(index: number): string {
    return `slash-command-option-${index}`;
  }

  function isSlashCommandTarget(target: EventTarget | null): boolean {
    if (!(target instanceof Node)) return false;
    return (
      target === composer ||
      Boolean(document.getElementById("slash-command-list")?.contains(target))
    );
  }

  function dismissSlashMenuOutside(event: FocusEvent | PointerEvent): void {
    if (slashMenuOpen && !isSlashCommandTarget(event.target)) {
      slashMenuDismissed = true;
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
    } else if (
      config.attachments.enabled &&
      !generating &&
      !recording &&
      matchesShortcut(event, config.shortcuts.openAttachments)
    ) {
      event.preventDefault();
      attachmentPicker?.click();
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
    fileUrls.forEach((url) => URL.revokeObjectURL(url));
    fileUrls.clear();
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
    if (event.target !== event.currentTarget) return;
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
    } else if (event.key === "Enter" || event.key === " ") {
      const media = message.attachments?.filter(
        (attachment) =>
          attachment.previewable !== false &&
          (attachment.contentType.startsWith("image/") ||
            attachment.contentType.startsWith("video/")),
      );
      if (media?.length === 1 && config.richContent.mediaPreviews) {
        event.preventDefault();
        activeMedia = media[0];
        return;
      }

      const messageElement = event.currentTarget as HTMLElement;
      const links = Array.from(
        messageElement.querySelectorAll<HTMLAnchorElement>("a[href]"),
      );
      const uniqueLinks = new Map(
        links.map((link) => [link.href, link] as const),
      );
      if (uniqueLinks.size === 1) {
        event.preventDefault();
        uniqueLinks.values().next().value?.click();
        return;
      }

      if (message.kind !== "voice") return;
      event.preventDefault();
      const audio = messageElement.querySelector("audio");
      if (!audio) return;
      if (audio.paused) {
        await audio.play();
      } else {
        audio.pause();
      }
    }
  }

  function messageActionHint(message: ChatMessage): string | undefined {
    const media = message.attachments?.filter(
      (attachment) =>
        attachment.previewable !== false &&
        (attachment.contentType.startsWith("image/") ||
          attachment.contentType.startsWith("video/")),
    );
    if (media?.length === 1 && config.richContent.mediaPreviews) {
      return touchFirst
        ? ` Activate to preview ${media[0]!.name}.`
        : ` Press Enter to preview ${media[0]!.name}.`;
    }
    if (message.kind === "voice") {
      return touchFirst
        ? " Activate to play or pause."
        : " Press Enter to play or pause.";
    }
    if (
      config.richContent.hyperlinks &&
      extractLinks(message.content, 2).length === 1
    ) {
      return touchFirst
        ? " Activate to open the link."
        : " Press Enter to open the link.";
    }
    return undefined;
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

<svelte:window
  onfocusin={dismissSlashMenuOutside}
  onpointerdown={dismissSlashMenuOutside}
/>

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
      {#if config.connectors.enabled && config.connectors.providers.length}
        <button
          class="icon-button connector-trigger"
          type="button"
          aria-haspopup="dialog"
          onclick={() => {
            connectorManagerOpen = true;
          }}
        >
          <Plug aria-hidden="true" size={19} />
          <span>
            {connectedConnectorCount
              ? `${config.labels.connectors} · ${connectedConnectorCount}`
              : config.labels.addConnectors}
          </span>
        </button>
      {/if}
      {#if config.showThemePicker}
        <label class="theme-control">
          <span class="control-label">
            <Palette aria-hidden="true" size={16} />
            Theme
          </span>
          <select
            bind:value={selectedTheme}
            aria-describedby={!touchFirst &&
            describeShortcut(config.shortcuts.nextTheme)
              ? "theme-shortcut-help"
              : undefined}
          >
            {#each config.themes as theme}
              <option value={theme}>{theme.replace("-", " ")}</option>
            {/each}
          </select>
        </label>
      {/if}

      {#if config.showSoundToggle && Object.keys(config.sounds).length}
        <button
          class="icon-button"
          type="button"
          aria-describedby={!touchFirst &&
          describeShortcut(config.shortcuts.toggleSounds)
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
            aria-describedby={!touchFirst &&
            describeShortcut(config.shortcuts.focusHistory)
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
        aria-describedby={!touchFirst &&
        describeShortcut(config.shortcuts.focusMessages)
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
            {#if config.suggestedPrompts.length && !draft.trim() && !selectedAttachments.length}
              <section
                class="suggested-prompts"
                aria-labelledby="suggested-prompts-title"
                aria-describedby="suggested-prompts-description"
              >
                <h3 id="suggested-prompts-title">
                  {config.labels.suggestedPrompts}
                </h3>
                <p id="suggested-prompts-description">
                  {config.labels.suggestedPromptsDescription}
                </p>
                <ul>
                  {#each config.suggestedPrompts as suggestion (suggestion.label)}
                    <li>
                      <button
                        type="button"
                        disabled={generating}
                        onclick={() =>
                          void submitSuggestedPrompt(suggestion.prompt)}
                      >
                        <Send aria-hidden="true" size={17} />
                        <span>
                          <strong>{suggestion.label}</strong>
                          {#if suggestion.prompt !== suggestion.label}
                            <span>{suggestion.prompt}</span>
                          {/if}
                        </span>
                      </button>
                    </li>
                  {/each}
                </ul>
              </section>
            {/if}
          </div>
        {/if}

        {#each messages as message, index (message.id)}
          <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions (Roving focus is required while nested controls remain independently operable.) -->
          <div
            class:message-user={message.role === "user"}
            class="message"
            role="listitem"
            tabindex={index === activeMessageIndex ? 0 : -1}
            data-message-index={index}
            aria-label={`${
              message.role === "user" ? config.labels.userName : config.title
            }: ${messageAccessibleContent(message)}${messageActionHint(message) ?? ""}`}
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
              {#if config.showCopyButton && message.kind !== "voice" && message.content}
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
                  data-voice-message-id={message.id}
                  src={message.audioUrl}
                  onplay={(event) => pauseOtherVoiceNotes(event.currentTarget)}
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
              {#if config.voice.showTranscripts && message.content && message.content !== config.labels.voiceNote}
                <p class="voice-transcript-text">{message.content}</p>
              {/if}
            {:else if message.content && message.kind !== "form"}
              <MarkdownContent
                content={message.content}
                markdown={config.richContent.markdown}
                hyperlinks={config.richContent.hyperlinks}
              />
              {#if config.richContent.hyperlinks}
                <LinkPreviews
                  content={message.content}
                  config={config.richContent}
                  labels={config.labels}
                />
              {/if}
            {/if}
            {#if message.attachments?.length}
              <ul
                class="message-attachments"
                aria-label={config.labels.attachments}
              >
                {#each message.attachments as attachment}
                  <FileAttachment
                    {attachment}
                    labels={config.labels}
                    allowPreview={config.richContent.mediaPreviews &&
                      attachment.previewable !== false}
                    allowDownload={config.richContent.downloads}
                    onpreview={() => {
                      activeMedia = attachment;
                    }}
                  />
                {/each}
              </ul>
              <span
                class:delivery-error={message.delivery === "error"}
                class="attachment-delivery delivery-status"
              >
                {#if message.delivery === "sending"}
                  <LoaderCircle
                    class="status-spinner"
                    aria-hidden="true"
                    size={14}
                  />
                  {config.labels.sendingAttachments}
                {:else if message.delivery === "error"}
                  <TriangleAlert aria-hidden="true" size={14} />
                  Failed to send
                {:else}
                  <CircleCheck aria-hidden="true" size={14} />
                  Sent
                {/if}
              </span>
            {/if}
            {#if message.kind === "form" && message.form}
              <FormMessage
                form={message.form}
                disabled={generating}
                onsubmit={(values) => submitChatForm(message.form!.id, values)}
              />
            {/if}
          </div>
        {/each}

        {#if streamingText}
          <article class="message message-streaming" aria-hidden="true">
            <div class="message-author">
              <span class="message-avatar">
                <Bot size={15} strokeWidth={2.2} />
              </span>
              <h2>{config.title}</h2>
            </div>
            <MarkdownContent
              content={streamingText}
              markdown={config.richContent.markdown}
              hyperlinks={config.richContent.hyperlinks}
            />
            <span class="cursor" aria-hidden="true"></span>
          </article>
        {/if}
      </div>
    </div>

    {#if errorMessage}
      <div class="error-banner" role="alert">
        <TriangleAlert aria-hidden="true" size={20} />
        <div>
          <strong>{config.labels.errorTitle}</strong>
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
      {#if config.attachments.enabled}
        <input
          hidden
          bind:this={attachmentPicker}
          type="file"
          multiple
          accept={(config.attachments.mimeTypes ?? []).join(",")}
          onchange={chooseAttachments}
        />
        {#if selectedAttachments.length}
          <ul
            class="selected-attachments"
            aria-label={config.labels.selectedAttachments}
          >
            {#each selectedAttachments as attachment, index (`${attachment.name}-${attachment.size}-${attachment.lastModified}`)}
              <li>
                <span class="attachment-file-icon" aria-hidden="true">
                  {#if attachment.type.startsWith("image/")}
                    <Image size={18} strokeWidth={2.2} />
                  {:else}
                    <FileText size={18} strokeWidth={2.2} />
                  {/if}
                </span>
                <span class="attachment-file-details">
                  <strong>{attachment.name}</strong>
                  <span>
                    {attachmentTypeLabel(attachment.type)} ·
                    {formatFileSize(attachment.size)}
                  </span>
                </span>
                <button
                  type="button"
                  aria-label={`${config.labels.removeAttachment}: ${attachment.name}`}
                  title={`${config.labels.removeAttachment}: ${attachment.name}`}
                  onclick={() => removeAttachment(index)}
                >
                  <X aria-hidden="true" size={17} strokeWidth={2.5} />
                </button>
              </li>
            {/each}
          </ul>
        {/if}
      {/if}
      <div class="composer-row">
        {#if recordingLocked}
          <div
            class="locked-recording-controls"
            role="group"
            aria-label="Voice recording controls"
          >
            <p class="locked-recording-status" aria-live="polite">
              <AudioLines aria-hidden="true" size={20} />
              <span>
                {recordingPaused ? "Recording paused" : config.labels.recording}
                · {recordingSeconds}s
              </span>
            </p>
            <button
              class="icon-button discard-recording-button"
              type="button"
              aria-label={config.labels.discardRecording}
              onclick={cancelRecording}
            >
              <Trash2 aria-hidden="true" size={19} />
              <span>{config.labels.discardRecording}</span>
            </button>
            <button
              class="icon-button"
              type="button"
              aria-label={recordingPaused
                ? config.labels.resumeRecording
                : config.labels.pauseRecording}
              onclick={recordingPaused ? resumeRecording : pauseRecording}
            >
              {#if recordingPaused}
                <Play aria-hidden="true" size={19} />
                <span>{config.labels.resumeRecording}</span>
              {:else}
                <Pause aria-hidden="true" size={19} />
                <span>{config.labels.pauseRecording}</span>
              {/if}
            </button>
            <button
              class="primary-button"
              type="button"
              onclick={() => void stopRecording()}
            >
              <Send aria-hidden="true" size={18} />
              <span>{config.labels.sendVoiceNote}</span>
            </button>
          </div>
        {:else}
          <div class="composer-input">
            <textarea
              id="message"
              bind:this={composer}
              value={draft}
              oninput={updateDraft}
              onkeydown={keydown}
              onfocus={() => {
                slashMenuDismissed = false;
              }}
              rows="1"
              placeholder={config.labels.placeholder}
              aria-autocomplete={config.slashCommands.length
                ? "list"
                : undefined}
              aria-haspopup={config.slashCommands.length
                ? "listbox"
                : undefined}
              aria-controls={slashMenuOpen ? "slash-command-list" : undefined}
              aria-activedescendant={slashMenuOpen
                ? slashCommandOptionId(activeSlashCommandIndex)
                : undefined}
              aria-describedby={`${
                !touchFirst && describeShortcut(config.shortcuts.focusComposer)
                  ? "composer-help composer-shortcut-help"
                  : "composer-help"
              }${
                config.messageInput.maxLength !== null
                  ? " message-character-limit"
                  : ""
              }`}></textarea>

            {#if slashMenuOpen}
              <section class="slash-command-menu">
                <div class="slash-command-heading">
                  <strong id="slash-command-title">
                    {config.labels.slashCommands}
                  </strong>
                  <span aria-hidden="true">{matchingSlashCommands.length}</span>
                </div>
                <p id="slash-command-description">
                  {touchFirst
                    ? config.labels.mobileSlashCommandsDescription
                    : config.labels.slashCommandsDescription}
                </p>
                <div
                  id="slash-command-list"
                  role="listbox"
                  aria-labelledby="slash-command-title"
                  aria-describedby="slash-command-description"
                >
                  {#each matchingSlashCommands as command, index (command.command)}
                    <button
                      id={slashCommandOptionId(index)}
                      type="button"
                      role="option"
                      tabindex="-1"
                      aria-selected={index === activeSlashCommandIndex}
                      onfocus={() => {
                        activeSlashCommandIndex = index;
                      }}
                      onmouseenter={() => {
                        activeSlashCommandIndex = index;
                      }}
                      onmousedown={(event) => {
                        event.preventDefault();
                      }}
                      onclick={() => void submitSlashCommand(command.command)}
                    >
                      <code>{command.command}</code>
                      <span>{command.description}</span>
                    </button>
                  {/each}
                </div>
                <span class="sr-only" role="status">
                  {matchingSlashCommands.length}
                  {matchingSlashCommands.length === 1 ? "command" : "commands"}
                  available.
                </span>
              </section>
            {/if}
          </div>

          {#if config.attachments.enabled}
            <button
              class="attachment-button"
              type="button"
              disabled={generating || recording}
              aria-describedby={`attachment-help${
                !touchFirst &&
                describeShortcut(config.shortcuts.openAttachments)
                  ? " attachment-shortcut-help"
                  : ""
              }`}
              onclick={() => attachmentPicker?.click()}
            >
              <Paperclip aria-hidden="true" size={19} strokeWidth={2.3} />
              <span>{config.labels.attachFiles}</span>
            </button>
          {/if}

          {#if config.voice.enabled}
            <button
              class:recording-button={recording}
              class:hold-pending={voiceHoldPending}
              class="voice-button"
              type="button"
              disabled={generating}
              aria-label={recording
                ? config.labels.stopRecording
                : config.labels.startRecording}
              aria-describedby={`recording-hold-help${
                !touchFirst &&
                describeShortcut(config.shortcuts.toggleRecording)
                  ? " recording-shortcut-help"
                  : ""
              }`}
              onpointerdown={voicePointerDown}
              onpointermove={(event) => void voicePointerMove(event)}
              onpointerup={(event) => void voicePointerUp(event)}
              onpointercancel={(event) => void voicePointerCancel(event)}
              oncontextmenu={(event) => {
                if (usesTouchKeyboard()) event.preventDefault();
              }}
              onclick={voiceButtonClick}
            >
              {#if recording}
                <CircleStop aria-hidden="true" size={19} />
                <span>{config.labels.stopRecording}</span>
                <span class="recording-time" aria-hidden="true">
                  {recordingSeconds}s
                </span>
              {:else}
                <Mic aria-hidden="true" size={19} />
                <span>{config.labels.startRecording}</span>
              {/if}
            </button>
          {/if}

          {#if generating}
            <button
              class="primary-button stop-button"
              type="button"
              aria-describedby={!touchFirst &&
              describeShortcut(config.shortcuts.stopResponse)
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
              disabled={generating ||
                (!draft.trim() && !selectedAttachments.length)}
              aria-describedby={!touchFirst &&
              describeShortcut(config.shortcuts.sendMessage)
                ? "send-shortcut-help"
                : undefined}
            >
              <Send aria-hidden="true" size={18} />
              <span>{config.labels.send}</span>
            </button>
          {/if}
        {/if}
      </div>
      {#if config.attachments.enabled}
        <p class="attachment-help" id="attachment-help">
          {attachmentHelp()}
        </p>
      {/if}
      {#if config.messageInput.maxLength !== null && config.messageInput.showCharacterCount}
        <p
          class="character-count"
          id="message-character-count"
          aria-live="polite"
        >
          {[...draft].length} / {config.messageInput.maxLength}
          {config.labels.characters}
        </p>
      {/if}
      {#if config.messageInput.maxLength !== null}
        <p class="sr-only" id="message-character-limit">
          You can enter up to {config.messageInput.maxLength}
          {config.labels.characters}.
        </p>
      {/if}
      <p id="composer-help" hidden>
        {touchFirst
          ? config.labels.mobileComposerHelp
          : config.labels.composerHelp}
        {#if config.slashCommands.length}
          {config.labels.slashCommandsHint}
        {/if}
      </p>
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
      {#if describeShortcut(config.shortcuts.openAttachments)}
        <span id="attachment-shortcut-help">
          Keyboard shortcut: {describeShortcut(
            config.shortcuts.openAttachments,
          )}.
        </span>
      {/if}
      {#if describeShortcut(config.shortcuts.toggleRecording)}
        <span id="recording-shortcut-help">
          Keyboard shortcut: {describeShortcut(
            config.shortcuts.toggleRecording,
          )}.
        </span>
      {/if}
      {#if config.voice.enabled}
        <span id="recording-hold-help">
          On touchscreens, press and hold to record. Release to send, slide left
          to discard, or slide up to lock recording controls.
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

  {#if activeMedia}
    <MediaViewer
      attachment={activeMedia}
      labels={config.labels}
      allowDownload={config.richContent.downloads}
      seekSeconds={config.richContent.videoSeekSeconds}
      {touchFirst}
      onclose={() => {
        activeMedia = undefined;
      }}
    />
  {/if}

  {#if connectorManagerOpen}
    <ConnectorManager
      providers={config.connectors.providers}
      labels={config.labels}
      onconnectedcountchange={(count) => {
        connectedConnectorCount = count;
      }}
      onclose={() => {
        connectorManagerOpen = false;
      }}
    />
  {/if}

  <div class="sr-only" aria-hidden="true" data-ui-status>
    {status}
  </div>
  <div class="sr-only" role="status" aria-live="polite" aria-atomic="true">
    {announcement}
  </div>
</div>
