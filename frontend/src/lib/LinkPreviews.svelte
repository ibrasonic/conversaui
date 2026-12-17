<script lang="ts">
  import { ExternalLink, Play } from "@lucide/svelte";

  import { extractLinks, youtubeVideoId } from "./markdown";
  import type { Labels, RichContentConfig } from "./types";

  let {
    content,
    config,
    labels,
  }: {
    content: string;
    config: RichContentConfig;
    labels: Labels;
  } = $props();

  let loadedVideos = $state<Record<string, boolean>>({});
  const links = $derived(
    config.linkPreviews
      ? extractLinks(content, config.maxLinkPreviews ?? 3)
      : [],
  );

  function displayUrl(url: string): string {
    const parsed = new URL(url);
    const path = `${parsed.pathname}${parsed.search}`;
    return `${parsed.hostname}${path === "/" ? "" : path}`;
  }
</script>

{#if links.length}
  <div class="link-previews" aria-label="Link previews">
    {#each links as url}
      {@const videoId = config.youtubePreviews
        ? youtubeVideoId(url)
        : undefined}
      {#if videoId}
        <section class="youtube-preview" aria-label="YouTube video preview">
          {#if loadedVideos[videoId]}
            <iframe
              src={`https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1`}
              title="YouTube video player"
              allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
            ></iframe>
          {:else}
            <button
              type="button"
              class="load-video"
              onclick={() => {
                loadedVideos[videoId] = true;
              }}
            >
              <span class="play-icon" aria-hidden="true">
                <Play size={24} fill="currentColor" />
              </span>
              <span>
                <strong>{labels.loadVideo}</strong>
                <small>{labels.externalMediaNotice}</small>
              </span>
            </button>
          {/if}
          <a href={url} target="_blank" rel="noopener noreferrer">
            {labels.openLink}: YouTube
            <ExternalLink aria-hidden="true" size={15} />
          </a>
        </section>
      {:else}
        <a
          class="link-card"
          href={url}
          target="_blank"
          rel="noopener noreferrer"
        >
          <span>
            <strong>{new URL(url).hostname}</strong>
            <small>{displayUrl(url)}</small>
          </span>
          <ExternalLink aria-hidden="true" size={18} />
        </a>
      {/if}
    {/each}
  </div>
{/if}

<style>
  .link-previews {
    display: grid;
    gap: 8px;
    margin-top: 10px;
  }

  .link-card,
  .youtube-preview {
    overflow: hidden;
    color: var(--text);
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 11px;
  }

  .link-card {
    display: flex;
    min-height: 56px;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 10px 12px;
    text-decoration: none;
  }

  .link-card:hover {
    border-color: var(--primary);
    box-shadow: 0 6px 16px rgb(26 39 70 / 10%);
  }

  .link-card span {
    display: grid;
    min-width: 0;
    gap: 2px;
  }

  .link-card small,
  .load-video small {
    overflow: hidden;
    color: var(--text-muted);
    font-size: 0.76rem;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .link-card :global(svg) {
    flex: 0 0 auto;
    color: var(--primary);
  }

  .youtube-preview iframe {
    display: block;
    width: 100%;
    aspect-ratio: 16 / 9;
    border: 0;
  }

  .load-video {
    display: flex;
    width: 100%;
    min-height: 132px;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 18px;
    color: var(--text);
    background:
      linear-gradient(
        135deg,
        color-mix(in srgb, var(--primary) 12%, transparent),
        transparent
      ),
      var(--surface-muted);
    border: 0;
  }

  .load-video > span:last-child {
    display: grid;
    gap: 4px;
    text-align: left;
  }

  .play-icon {
    display: grid;
    width: 48px;
    height: 48px;
    flex: 0 0 auto;
    place-items: center;
    color: var(--primary-text);
    background: var(--primary);
    border-radius: 50%;
  }

  .youtube-preview > a {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 9px 11px;
    color: var(--primary);
    font-size: 0.82rem;
    font-weight: 700;
  }
</style>
