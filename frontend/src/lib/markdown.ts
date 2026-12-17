import DOMPurify from "dompurify";
import { marked } from "marked";

const ALLOWED_TAGS = [
  "a",
  "blockquote",
  "br",
  "code",
  "del",
  "em",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "hr",
  "li",
  "ol",
  "p",
  "pre",
  "strong",
  "table",
  "tbody",
  "td",
  "th",
  "thead",
  "tr",
  "ul",
];

export function renderMarkdown(
  content: string,
  markdown = true,
  hyperlinks = true,
): string {
  const rendered = markdown
    ? (marked.parse(content, {
        async: false,
        breaks: true,
        gfm: true,
      }) as string)
    : `<p>${escapeHtml(content).replaceAll("\n", "<br>")}</p>`;
  const sanitized = DOMPurify.sanitize(rendered, {
    ALLOWED_TAGS,
    ALLOWED_ATTR: ["href", "title"],
    ALLOW_DATA_ATTR: false,
  });
  const template = document.createElement("template");
  template.innerHTML = sanitized;

  for (const link of template.content.querySelectorAll("a")) {
    const href = link.getAttribute("href");
    if (!hyperlinks || !href || !isSafeLink(href)) {
      link.replaceWith(...link.childNodes);
      continue;
    }
    if (/^https?:/i.test(href)) {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
  }
  return template.innerHTML;
}

export function extractLinks(content: string, limit: number): string[] {
  if (limit <= 0) return [];
  const template = document.createElement("template");
  template.innerHTML = renderMarkdown(content);
  const links: string[] = [];
  for (const link of template.content.querySelectorAll<HTMLAnchorElement>(
    "a[href]",
  )) {
    const href = link.href;
    if (!/^https?:/i.test(href) || links.includes(href)) continue;
    links.push(href);
    if (links.length === limit) break;
  }
  return links;
}

export function markdownToText(content: string): string {
  const template = document.createElement("template");
  template.innerHTML = renderMarkdown(content);
  return (template.content.textContent ?? "").replace(/\s+/g, " ").trim();
}

export function youtubeVideoId(url: string): string | undefined {
  try {
    const parsed = new URL(url);
    const host = parsed.hostname.replace(/^www\./, "");
    let id: string | null = null;
    if (host === "youtu.be") id = parsed.pathname.split("/")[1] ?? null;
    if (host === "youtube.com" || host === "m.youtube.com") {
      if (parsed.pathname === "/watch") id = parsed.searchParams.get("v");
      if (
        parsed.pathname.startsWith("/shorts/") ||
        parsed.pathname.startsWith("/embed/")
      ) {
        id = parsed.pathname.split("/")[2] ?? null;
      }
    }
    return id && /^[A-Za-z0-9_-]{11}$/.test(id) ? id : undefined;
  } catch {
    return undefined;
  }
}

function isSafeLink(href: string): boolean {
  try {
    const parsed = new URL(href, window.location.href);
    return ["http:", "https:", "mailto:"].includes(parsed.protocol);
  } catch {
    return false;
  }
}

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
