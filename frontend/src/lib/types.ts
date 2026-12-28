export type MessageRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  kind?: "text" | "voice" | "form";
  audioUrl?: string;
  audioLabel?: string;
  durationSeconds?: number;
  delivery?: "sending" | "sent" | "error";
  attachments?: MessageAttachment[];
  form?: ChatFormData;
}

export interface MessageAttachment {
  name: string;
  size: number;
  contentType: string;
  url?: string;
  downloadUrl?: string;
  previewable?: boolean;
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
  showSoundToggle: boolean;
  logo: string | null;
  sounds: Record<string, SoundConfig>;
  voice: VoiceConfig;
  attachments: AttachmentConfig;
  richContent: RichContentConfig;
  messageInput: MessageInputConfig;
  connectors: ConnectorsConfig;
  suggestedPrompts: SuggestedPromptConfig[];
  slashCommands: SlashCommandConfig[];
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

export interface RichContentConfig {
  markdown: boolean;
  hyperlinks: boolean;
  linkPreviews: boolean;
  youtubePreviews: boolean;
  mediaPreviews: boolean;
  downloads: boolean;
  maxLinkPreviews: number;
  videoSeekSeconds: number;
}

export interface MessageInputConfig {
  maxLength: number | null;
  showCharacterCount: boolean;
}

export interface SuggestedPromptConfig {
  label: string;
  prompt: string;
}

export interface SlashCommandConfig {
  command: string;
  description: string;
}

export type ConnectorIcon =
  | "calendar"
  | "cloud"
  | "database"
  | "drive"
  | "link"
  | "mail"
  | "message"
  | "notebook"
  | "plug";

export interface ConnectorCapabilityConfig {
  id: string;
  name: string;
  description: string;
  requiresConfirmation: boolean;
}

export interface ConnectorConfig {
  id: string;
  name: string;
  description: string;
  icon: ConnectorIcon;
  statusEndpoint: string;
  connectUrl: string;
  manageUrl: string | null;
  disconnectEndpoint: string | null;
  capabilities: ConnectorCapabilityConfig[];
  privacyNotice: string;
}

export interface ConnectorsConfig {
  enabled: boolean;
  providers: ConnectorConfig[];
}

export type ConnectorState =
  "available" | "connected" | "disconnected" | "reconnect_required";

export interface ConnectorStatus {
  state: ConnectorState;
  accountLabel?: string;
}

export type FormFieldType =
  | "text"
  | "textarea"
  | "email"
  | "tel"
  | "number"
  | "combobox"
  | "select"
  | "radio"
  | "checkbox"
  | "checkbox_group"
  | "date";

export interface FormOption {
  value: string;
  label: string;
}

export interface FormFieldData {
  name: string;
  label: string;
  type: FormFieldType;
  required: boolean;
  description: string;
  placeholder: string;
  options: FormOption[];
  minLength: number | null;
  maxLength: number | null;
  minValue: number | null;
  maxValue: number | null;
  minDate: string | null;
  maxDate: string | null;
}

export interface ChatFormData {
  id: string;
  name: string;
  title: string;
  description: string;
  submitLabel: string;
  successMessage: string;
  fields: FormFieldData[];
}

export type FormValue = string | number | boolean | string[];

export interface FormSubmitResult {
  success: boolean;
  submitted?: boolean;
  fieldErrors?: Record<string, string>;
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
  suggestedPrompts: string;
  suggestedPromptsDescription: string;
  slashCommands: string;
  slashCommandsDescription: string;
  mobileSlashCommandsDescription: string;
  slashCommandsHint: string;
  message: string;
  placeholder: string;
  send: string;
  stopResponse: string;
  startRecording: string;
  stopRecording: string;
  pauseRecording: string;
  resumeRecording: string;
  discardRecording: string;
  sendVoiceNote: string;
  recording: string;
  sendingVoiceNote: string;
  voiceNote: string;
  attachFiles: string;
  removeAttachment: string;
  selectedAttachments: string;
  sendingAttachments: string;
  attachments: string;
  previewFile: string;
  downloadFile: string;
  closePreview: string;
  openLink: string;
  loadVideo: string;
  externalMediaNotice: string;
  muteSounds: string;
  enableSounds: string;
  copyMessage: string;
  copied: string;
  characters: string;
  errorTitle: string;
  backendError: string;
  addConnectors: string;
  connectors: string;
  availableConnector: string;
  connectorStatus: string;
  connectorCapabilities: string;
  confirmationRequired: string;
  connect: string;
  reconnect: string;
  manage: string;
  disconnect: string;
  cancel: string;
  tryAgain: string;
  closeConnectors: string;
  disconnectConnector: string;
  disconnectWarning: string;
  statusAvailable: string;
  statusConnected: string;
  statusDisconnected: string;
  statusReconnectRequired: string;
  statusUnavailable: string;
  statusLoading: string;
  statusDisconnecting: string;
  userName: string;
  composerHelp: string;
  mobileComposerHelp: string;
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
  | "run_started"
  | "text_delta"
  | "audio_message"
  | "file_message"
  | "form_message"
  | "run_finished"
  | "run_error";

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
    downloadUrl?: string;
    filename?: string;
    size?: number;
    previewable?: boolean;
    id?: string;
    name?: string;
    title?: string;
    description?: string;
    submitLabel?: string;
    successMessage?: string;
    fields?: FormFieldData[];
  };
}
