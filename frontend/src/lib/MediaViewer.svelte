<script lang="ts">
  import { onDestroy, onMount, tick } from "svelte";
  import {
    Download,
    Maximize,
    Minimize,
    Pause,
    Play,
    RotateCcw,
    RotateCw,
    Volume2,
    VolumeX,
    X,
  } from "@lucide/svelte";

  import { triggerSafeDownload } from "./download";
  import { formatDuration } from "./format";
  import type { Labels, MessageAttachment } from "./types";

  let {
    attachment,
    labels,
    allowDownload,
    seekSeconds,
    touchFirst,
    onclose,
  }: {
    attachment: MessageAttachment;
    labels: Labels;
    allowDownload: boolean;
    seekSeconds: number;
    touchFirst: boolean;
    onclose: () => void;
  } = $props();

  let dialog: HTMLDialogElement;
  let video = $state<HTMLVideoElement>();
  let player = $state<HTMLElement>();
  let playButton = $state<HTMLButtonElement>();
  let playing = $state(false);
  let muted = $state(false);
  let volume = $state(1);
  let currentTime = $state(0);
  let duration = $state(0);
  let fullscreen = $state(false);
  let volumeAnnouncement = $state("");
  let downloadAnnouncement = $state("");
  let exitingFullscreenWithEnter = false;
  const previousFocus = document.activeElement as HTMLElement | null;
  const isVideo = $derived(attachment.contentType.startsWith("video/"));

  onMount(async () => {
    dialog.showModal();
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", handleViewerKeydown, true);
    document.addEventListener("focusin", containFocus, true);
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    await tick();
    (isVideo ? playButton : dialog)?.focus();
  });

  onDestroy(() => {
    window.removeEventListener("keydown", handleViewerKeydown, true);
    document.removeEventListener("focusin", containFocus, true);
    document.removeEventListener("fullscreenchange", handleFullscreenChange);
    document.body.style.overflow = "";
    if (document.fullscreenElement === player) void document.exitFullscreen();
    if (dialog.open) dialog.close();
    previousFocus?.focus();
  });

  function containFocus(event: FocusEvent): void {
    if (event.target instanceof Node && !dialog.contains(event.target)) {
      (isVideo ? playButton : dialog)?.focus();
    }
  }

  function handleViewerKeydown(event: KeyboardEvent): void {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      onclose();
      return;
    }
    if (!video) return;
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      seekBy(-seekSeconds);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      seekBy(seekSeconds);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      adjustVolume(0.1);
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      adjustVolume(-0.1);
    } else if (event.key.toLowerCase() === "m") {
      event.preventDefault();
      toggleMuted();
    } else if (
      event.key === " " &&
      !(event.target instanceof HTMLInputElement)
    ) {
      event.preventDefault();
      void togglePlayback();
    } else if (event.key === "Enter") {
      event.preventDefault();
      event.stopPropagation();
      void toggleFullscreen();
    }
  }

  async function togglePlayback(): Promise<void> {
    if (!video) return;
    if (video.paused) await video.play();
    else video.pause();
  }

  function seekBy(seconds: number): void {
    if (!video) return;
    const upperBound = Number.isFinite(video.duration)
      ? video.duration
      : video.currentTime + Math.max(0, seconds);
    video.currentTime = Math.max(
      0,
      Math.min(upperBound, video.currentTime + seconds),
    );
    currentTime = video.currentTime;
  }

  function seekTo(value: string): void {
    if (!video) return;
    video.currentTime = Number(value);
    currentTime = video.currentTime;
  }

  function toggleMuted(): void {
    if (!video) return;
    video.muted = !video.muted;
    muted = video.muted;
  }

  function adjustVolume(change: number): void {
    if (!video) return;
    video.volume = Math.max(0, Math.min(1, video.volume + change));
    video.muted = video.volume === 0;
    volume = video.volume;
    muted = video.muted;
    volumeAnnouncement = `Volume ${Math.round(volume * 100)} percent.`;
  }

  async function toggleFullscreen(): Promise<void> {
    if (!player?.requestFullscreen) return;
    if (document.fullscreenElement === player) {
      exitingFullscreenWithEnter = true;
      await document.exitFullscreen();
    } else {
      await player.requestFullscreen();
    }
  }

  function handleFullscreenChange(): void {
    fullscreen = document.fullscreenElement === player;
    if (!fullscreen && exitingFullscreenWithEnter) {
      exitingFullscreenWithEnter = false;
      playButton?.focus();
    }
  }

  function download(): void {
    const url = attachment.downloadUrl ?? attachment.url;
    if (!url) return;
    try {
      triggerSafeDownload(url, attachment.name);
      downloadAnnouncement = `Download started: ${attachment.name}.`;
    } catch (error) {
      downloadAnnouncement =
        error instanceof Error
          ? error.message
          : "The file could not be downloaded.";
    }
  }
</script>

<dialog
  class="media-dialog"
  aria-labelledby="media-viewer-title"
  bind:this={dialog}
  oncancel={(event) => {
    event.preventDefault();
    onclose();
  }}
  onclick={(event) => {
    if (event.target === dialog) onclose();
  }}
>
  <div class="dialog-surface">
    <header>
      <h2 id="media-viewer-title">{attachment.name}</h2>
      <div class="viewer-actions">
        {#if allowDownload && (attachment.downloadUrl || attachment.url)}
          <button
            type="button"
            class="viewer-download"
            aria-label={`${labels.downloadFile}: ${attachment.name}`}
            title={labels.downloadFile}
            onclick={download}
          >
            <Download aria-hidden="true" size={20} />
            <span>Download</span>
          </button>
        {/if}
        <button
          type="button"
          aria-label={labels.closePreview}
          title={labels.closePreview}
          onclick={onclose}
        >
          <X aria-hidden="true" size={22} />
        </button>
      </div>
      <span class="sr-only" aria-live="polite">{downloadAnnouncement}</span>
    </header>

    <div class="media-stage">
      {#if attachment.contentType.startsWith("image/")}
        <img src={attachment.url} alt={attachment.name} />
      {:else if isVideo}
        <div
          class="video-player"
          role="application"
          aria-label={`Video player: ${attachment.name}`}
          aria-describedby="video-keyboard-help"
          bind:this={player}
        >
          <!-- svelte-ignore a11y_media_has_caption (User-provided media may not include a caption track; the custom player remains fully labelled and keyboard operable.) -->
          <video
            bind:this={video}
            src={attachment.url}
            preload="metadata"
            onplay={() => {
              playing = true;
            }}
            onpause={() => {
              playing = false;
            }}
            onvolumechange={() => {
              muted = video?.muted ?? false;
              volume = video?.volume ?? 1;
            }}
            onloadedmetadata={() => {
              duration = Number.isFinite(video?.duration)
                ? (video?.duration ?? 0)
                : 0;
            }}
            ontimeupdate={() => {
              currentTime = video?.currentTime ?? 0;
            }}
          >
            Your browser does not support this video.
          </video>

          <div class="video-controls" aria-label="Video controls">
            <button
              type="button"
              bind:this={playButton}
              aria-label={playing ? "Pause video" : "Play video"}
              title={playing ? "Pause video" : "Play video"}
              onclick={() => void togglePlayback()}
            >
              {#if playing}
                <Pause aria-hidden="true" size={20} fill="currentColor" />
              {:else}
                <Play aria-hidden="true" size={20} fill="currentColor" />
              {/if}
            </button>
            <button
              type="button"
              aria-label={`Rewind ${seekSeconds} seconds`}
              title={`Rewind ${seekSeconds} seconds`}
              onclick={() => seekBy(-seekSeconds)}
            >
              <RotateCcw aria-hidden="true" size={20} />
            </button>
            <span
              class="time-display"
              aria-label={`${formatDuration(currentTime)} elapsed`}
            >
              {formatDuration(currentTime)}
            </span>
            <input
              type="range"
              min="0"
              max={Math.max(duration, 0)}
              step="0.1"
              value={currentTime}
              aria-label="Video position"
              aria-valuetext={`${formatDuration(currentTime)} of ${formatDuration(duration)}`}
              oninput={(event) => seekTo(event.currentTarget.value)}
            />
            <span
              class="time-display"
              aria-label={`${formatDuration(duration)} total`}
            >
              {formatDuration(duration)}
            </span>
            <button
              type="button"
              aria-label={`Forward ${seekSeconds} seconds`}
              title={`Forward ${seekSeconds} seconds`}
              onclick={() => seekBy(seekSeconds)}
            >
              <RotateCw aria-hidden="true" size={20} />
            </button>
            <button
              type="button"
              aria-label={muted ? "Unmute video" : "Mute video"}
              title={muted ? "Unmute video" : "Mute video"}
              onclick={toggleMuted}
            >
              {#if muted}
                <VolumeX aria-hidden="true" size={20} />
              {:else}
                <Volume2 aria-hidden="true" size={20} />
              {/if}
            </button>
            <button
              type="button"
              aria-label={fullscreen
                ? "Exit video full screen"
                : "Enter video full screen"}
              title={fullscreen
                ? "Exit video full screen"
                : "Enter video full screen"}
              onclick={() => void toggleFullscreen()}
            >
              {#if fullscreen}
                <Minimize aria-hidden="true" size={20} />
              {:else}
                <Maximize aria-hidden="true" size={20} />
              {/if}
            </button>
            <span class="volume-display" aria-hidden="true">
              {Math.round(volume * 100)}%
            </span>
          </div>
          <p id="video-keyboard-help" class="keyboard-help">
            {#if touchFirst}
              Use the playback controls to play, pause, seek, change volume, or
              view full screen. Activate Close to leave the viewer.
            {:else}
              Space plays or pauses. Left and Right Arrow seek {seekSeconds}
              seconds. Up and Down Arrow change volume. M mutes or unmutes. Enter
              toggles full screen. Escape closes the viewer.
            {/if}
          </p>
          <span class="sr-only" aria-live="polite">{volumeAnnouncement}</span>
        </div>
      {/if}
    </div>
  </div>
</dialog>

<style>
  .media-dialog {
    width: min(1120px, calc(100% - clamp(24px, 6vw, 64px)));
    max-width: none;
    height: auto;
    max-height: calc(100dvh - clamp(24px, 6vw, 64px));
    padding: 0;
    overflow: hidden;
    color: var(--text);
    background: transparent;
    border: 0;
  }

  .media-dialog::backdrop {
    background: rgb(5 10 20 / 84%);
    backdrop-filter: blur(7px);
  }

  .dialog-surface {
    display: grid;
    max-height: inherit;
    overflow: hidden;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    box-shadow: 0 24px 80px rgb(0 0 0 / 45%);
  }

  header {
    display: flex;
    min-width: 0;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 12px 14px;
    border-bottom: 1px solid var(--border);
  }

  h2 {
    overflow: hidden;
    margin: 0;
    font-size: 1rem;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .viewer-actions {
    display: flex;
    flex: 0 0 auto;
    gap: 7px;
  }

  .viewer-actions button,
  .video-controls button {
    display: grid;
    width: 44px;
    min-height: 44px;
    place-items: center;
    padding: 0;
    color: var(--text);
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  .viewer-actions .viewer-download {
    width: auto;
    padding-inline: 11px;
  }

  .viewer-download span {
    font-size: 0.8rem;
    font-weight: 750;
  }

  .viewer-actions button:hover,
  .video-controls button:hover {
    color: var(--primary);
    border-color: var(--primary);
  }

  .media-stage {
    display: grid;
    min-height: 0;
    overflow: auto;
    padding: clamp(10px, 2vw, 20px);
    place-items: center;
    background: color-mix(in srgb, var(--canvas) 82%, black);
  }

  img,
  video {
    display: block;
    max-width: 100%;
    max-height: calc(100dvh - 230px);
    object-fit: contain;
    border-radius: 8px;
  }

  video {
    width: 100%;
    background: black;
  }

  .video-player {
    display: grid;
    width: 100%;
    place-items: center;
  }

  .video-player:fullscreen {
    align-content: center;
    padding: clamp(12px, 2vw, 24px);
    color: var(--text);
    background: var(--canvas);
  }

  .video-controls {
    display: grid;
    width: 100%;
    grid-template-columns:
      auto auto auto minmax(100px, 1fr)
      auto auto auto auto auto;
    gap: 7px;
    align-items: center;
    margin-top: 10px;
    padding: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
  }

  .video-controls input[type="range"] {
    width: 100%;
    accent-color: var(--primary);
  }

  .time-display {
    color: var(--text-muted);
    font-size: 0.78rem;
    font-variant-numeric: tabular-nums;
  }

  .volume-display {
    color: var(--text-muted);
    font-size: 0.75rem;
    font-variant-numeric: tabular-nums;
  }

  .keyboard-help {
    width: 100%;
    margin: 8px 0 0;
    color: var(--text-muted);
    font-size: 0.8rem;
    text-align: center;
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

  @media (max-width: 680px) {
    .media-dialog {
      width: 100%;
      height: 100%;
      max-height: 100%;
    }

    .dialog-surface {
      height: 100%;
      border: 0;
      border-radius: 0;
    }

    img,
    video {
      max-height: calc(100dvh - 290px);
    }

    .video-controls {
      grid-template-columns: repeat(4, minmax(44px, auto));
    }

    .video-controls input[type="range"] {
      grid-column: 1 / -1;
      grid-row: 1;
    }

    .viewer-actions .viewer-download {
      width: 44px;
      padding: 0;
    }

    .viewer-download span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
    }
  }
</style>
