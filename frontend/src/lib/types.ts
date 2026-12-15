export type MessageRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  kind?: "text" | "voice";
  audioUrl?: string;
  audioLabel?: string;
  durationSeconds?: number;
  delivery?: "sending" | "sent" | "error";
  attachments?: MessageAttachment[];
}

export interface MessageAttachment {
  name: string;
  size: number;
  contentType: string;
}

export interface HistoryMessage {
  role: MessageRole;
  content: string;
}

export interface AppConfig {
  title: string;
  description: string;
  theme: string;
  themeTokens: Record<string, string>;
  themes: string[];
  showThemePicker: boolean;
  showCopyButton: boolean;
  logo: string | null;
  sounds: Record<string, SoundConfig>;
  voice: VoiceConfig;
  attachments: AttachmentConfig;
  conversationHistory: ConversationHistoryConfig;
  labels: Labels;
  shortcuts: Shortcuts;
}

export interface SoundConfig {
  url: string;
  volume: number;
}

export interface VoiceConfig {
  enabled: boolean;
  endpoint?: string;
  autoplayResponses?: boolean;
  showTranscripts?: boolean;
  maxSeconds?: number;
  mimeTypes?: string[];
}

export interface AttachmentConfig {
  enabled: boolean;
  endpoint?: string;
  maxFiles?: number;
  maxFileSize?: number;
  maxTotalSize?: number;
  mimeTypes?: string[];
}

export interface ConversationHistoryConfig {
  enabled: boolean;
}

export interface Conversation {
  id: string;
  title: string;
  messages: HistoryMessage[];
}

export interface Labels {
  conversation: string;
  conversationHistory: string;
  openConversation: string;
  emptyTitle: string;
  emptyDescription: string;
  message: string;
  placeholder: string;
  send: string;
  stopResponse: string;
  startRecording: string;
  stopRecording: string;
  recording: string;
  sendingVoiceNote: string;
  voiceNote: string;
  attachFiles: string;
  removeAttachment: string;
  selectedAttachments: string;
  sendingAttachments: string;
  attachments: string;
  muteSounds: string;
  enableSounds: string;
  copyMessage: string;
  copied: string;
  userName: string;
  composerHelp: string;
}

export interface Shortcuts {
  sendMessage: string | null;
  stopResponse: string | null;
  focusHistory: string | null;
  focusMessages: string | null;
  focusComposer: string | null;
  openAttachments: string | null;
  toggleRecording: string | null;
  toggleSounds: string | null;
  copyLastMessage: string | null;
  nextTheme: string | null;
}

export type StreamEventType =
  "run_started" | "text_delta" | "audio_message" | "run_finished" | "run_error";

export interface StreamEvent {
  type: StreamEventType;
  run_id: string;
  protocol_version: string;
  data: {
    text?: string;
    message?: string;
    url?: string;
    contentType?: string | null;
    transcript?: string | null;
    inputTranscript?: string | null;
    label?: string;
  };
}
