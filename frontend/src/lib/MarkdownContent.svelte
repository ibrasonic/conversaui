<script lang="ts">
  import { renderMarkdown } from "./markdown";

  let {
    content,
    markdown = true,
    hyperlinks = true,
  }: {
    content: string;
    markdown?: boolean;
    hyperlinks?: boolean;
  } = $props();

  const html = $derived(renderMarkdown(content, markdown, hyperlinks));
</script>

<!-- Content is sanitized by DOMPurify and links are protocol-checked before rendering. -->
<div class="markdown-content">{@html html}</div>

<style>
  .markdown-content {
    overflow-wrap: anywhere;
    line-height: 1.6;
  }

  .markdown-content :global(:first-child) {
    margin-top: 0;
  }

  .markdown-content :global(:last-child) {
    margin-bottom: 0;
  }

  .markdown-content :global(p),
  .markdown-content :global(ul),
  .markdown-content :global(ol),
  .markdown-content :global(blockquote),
  .markdown-content :global(pre),
  .markdown-content :global(table) {
    margin: 0.65em 0;
  }

  .markdown-content :global(h1),
  .markdown-content :global(h2),
  .markdown-content :global(h3),
  .markdown-content :global(h4),
  .markdown-content :global(h5),
  .markdown-content :global(h6) {
    margin: 0.9em 0 0.35em;
    color: var(--text);
    font-size: 1em;
    line-height: 1.3;
    letter-spacing: normal;
    text-transform: none;
  }

  .markdown-content :global(h1) {
    font-size: 1.35em;
  }

  .markdown-content :global(h2) {
    font-size: 1.2em;
  }

  .markdown-content :global(a) {
    color: var(--primary);
    font-weight: 650;
    text-decoration-thickness: 0.09em;
    text-underline-offset: 0.16em;
  }

  .markdown-content :global(a:hover) {
    text-decoration-thickness: 0.15em;
  }

  .markdown-content :global(code) {
    padding: 0.12em 0.35em;
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 5px;
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
    font-size: 0.9em;
  }

  .markdown-content :global(pre) {
    max-width: 100%;
    overflow-x: auto;
    padding: 12px;
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  .markdown-content :global(pre code) {
    padding: 0;
    background: transparent;
    border: 0;
  }

  .markdown-content :global(blockquote) {
    padding-left: 12px;
    color: var(--text-muted);
    border-left: 4px solid var(--primary);
  }

  .markdown-content :global(table) {
    display: block;
    max-width: 100%;
    overflow-x: auto;
    border-collapse: collapse;
  }

  .markdown-content :global(th),
  .markdown-content :global(td) {
    padding: 7px 9px;
    border: 1px solid var(--border);
    text-align: left;
  }
</style>
