<script lang="ts">
  import { Download, Eye, FileText, Image, Video } from "@lucide/svelte";

  import { triggerSafeDownload } from "./download";
  import { attachmentTypeLabel, formatFileSize } from "./format";
  import type { Labels, MessageAttachment } from "./types";

  let {
    attachment,
    labels,
    allowPreview,
    allowDownload,
    onpreview,
  }: {
    attachment: MessageAttachment;
    labels: Labels;
    allowPreview: boolean;
    allowDownload: boolean;
    onpreview: (opener: HTMLButtonElement) => void;
  } = $props();

  const canPreview = $derived(
    allowPreview &&
      Boolean(attachment.url) &&
      (attachment.contentType.startsWith("image/") ||
        attachment.contentType.startsWith("video/")),
  );
  let downloadMessage = $state("");

  function download(): void {
    const url = attachment.downloadUrl ?? attachment.url;
    if (!url) return;
    try {
      triggerSafeDownload(url, attachment.name);
      downloadMessage = `Download started: ${attachment.name}.`;
    } catch (error) {
      downloadMessage =
        error instanceof Error
          ? error.message
          : "The file could not be downloaded.";
    }
  }
</script>

<li class:with-preview={canPreview}>
  {#if canPreview && attachment.contentType.startsWith("image/")}
    <button
      type="button"
      class="media-thumbnail"
      aria-label={`${labels.previewFile}: ${attachment.name}`}
      onclick={(event) => onpreview(event.currentTarget)}
    >
      <img src={attachment.url} alt="" loading="lazy" />
      <span class="preview-overlay" aria-hidden="true"><Eye size={19} /></span>
    </button>
  {:else}
    <span class="attachment-file-icon" aria-hidden="true">
      {#if attachment.contentType.startsWith("video/")}
        <Video size={18} strokeWidth={2.2} />
      {:else if attachment.contentType.startsWith("image/")}
        <Image size={18} strokeWidth={2.2} />
      {:else}
        <FileText size={18} strokeWidth={2.2} />
      {/if}
    </span>
  {/if}

  <span class="attachment-file-details">
    <strong title={attachment.name}>{attachment.name}</strong>
    <span>
      {attachmentTypeLabel(attachment.contentType)} ·
      {formatFileSize(attachment.size)}
    </span>
  </span>

  <span class="file-actions">
    {#if canPreview}
      <button
        type="button"
        aria-label={`${labels.previewFile}: ${attachment.name}`}
        title={labels.previewFile}
        onclick={(event) => onpreview(event.currentTarget)}
      >
        <Eye aria-hidden="true" size={17} />
      </button>
    {/if}
    {#if allowDownload && (attachment.downloadUrl || attachment.url)}
      <button
        type="button"
        class="download-button"
        aria-label={`${labels.downloadFile}: ${attachment.name}`}
        title={labels.downloadFile}
        onclick={download}
      >
        <Download aria-hidden="true" size={17} />
        <span>Download</span>
      </button>
    {/if}
  </span>
  <span class="sr-only" aria-live="polite">{downloadMessage}</span>
</li>

<style>
  li {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 10px;
    padding: 9px 10px;
    background: color-mix(in srgb, var(--surface-muted) 82%, transparent);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  li.with-preview {
    display: grid;
    grid-template-columns: 72px minmax(0, 1fr) auto;
  }

  .attachment-file-icon {
    display: grid;
    width: 34px;
    height: 34px;
    flex: 0 0 auto;
    place-items: center;
    color: var(--primary);
    background: color-mix(in srgb, var(--primary) 10%, var(--surface));
    border-radius: 9px;
  }

  .attachment-file-details {
    display: grid;
    min-width: 0;
    flex: 1;
    gap: 2px;
  }

  .attachment-file-details strong {
    overflow: hidden;
    font-size: 0.875rem;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .attachment-file-details > span {
    color: var(--text-muted);
    font-size: 0.76rem;
  }

  .media-thumbnail {
    position: relative;
    width: 72px;
    min-height: 54px;
    overflow: hidden;
    padding: 0;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
  }

  .media-thumbnail img {
    display: block;
    width: 100%;
    height: 54px;
    object-fit: cover;
  }

  .preview-overlay {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    color: white;
    background: rgb(0 0 0 / 46%);
    opacity: 0;
    transition: opacity var(--motion-fast) ease;
  }

  .media-thumbnail:hover .preview-overlay,
  .media-thumbnail:focus-visible .preview-overlay {
    opacity: 1;
  }

  .file-actions {
    display: flex;
    gap: 5px;
  }

  .file-actions button {
    display: grid;
    width: 36px;
    min-height: 36px;
    place-items: center;
    padding: 0;
    color: var(--text-muted);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
  }

  .file-actions .download-button {
    width: auto;
    padding-inline: 9px;
  }

  .file-actions .download-button span {
    font-size: 0.76rem;
    font-weight: 720;
  }

  .file-actions button:hover {
    color: var(--primary);
    border-color: var(--primary);
  }

  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }

  @media (max-width: 480px) {
    li.with-preview {
      grid-template-columns: 60px minmax(0, 1fr);
    }

    .media-thumbnail {
      width: 60px;
    }

    .file-actions {
      grid-column: 1 / -1;
      justify-content: flex-end;
    }

    .file-actions .download-button span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
    }

    .file-actions .download-button {
      width: 44px;
      padding: 0;
    }
  }
</style>
