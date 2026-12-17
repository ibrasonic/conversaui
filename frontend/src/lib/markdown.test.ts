import { describe, expect, it } from "vitest";

import {
  extractLinks,
  markdownToText,
  renderMarkdown,
  youtubeVideoId,
} from "./markdown";

describe("renderMarkdown", () => {
  it("renders common model Markdown without displaying syntax markers", () => {
    const html = renderMarkdown(
      "# Heading\n\n**Strong** and *emphasis*\n\n- One\n- Two",
    );

    expect(html).toContain("<h1>Heading</h1>");
    expect(html).toContain("<strong>Strong</strong>");
    expect(html).toContain("<em>emphasis</em>");
    expect(html).not.toContain("**");
    expect(html).not.toContain("# Heading");
  });

  it("sanitizes HTML and unsafe link protocols", () => {
    const html = renderMarkdown(
      "<img src=x onerror=alert(1)> [unsafe](javascript:alert(1)) <script>alert(1)</script>",
    );

    expect(html).not.toContain("<img");
    expect(html).not.toContain("<script");
    expect(html).not.toContain("javascript:");
    expect(html).toContain("unsafe");
  });

  it("adds safe external-link protections", () => {
    const html = renderMarkdown("Visit https://example.com.");

    expect(html).toContain('target="_blank"');
    expect(html).toContain('rel="noopener noreferrer"');
  });

  it("can disable Markdown and hyperlinks independently", () => {
    const html = renderMarkdown("**plain** https://example.com", false, false);

    expect(html).toContain("**plain**");
    expect(html).not.toContain("<strong>");
    expect(html).not.toContain("<a");
  });

  it("provides clean text for screen-reader announcements", () => {
    expect(markdownToText("# Heading\n\n**Important**")).toBe(
      "Heading Important",
    );
  });

  it("renders provider responses containing tables, breaks, quotes, and code", () => {
    const html = renderMarkdown(`## CSRF Primer

| Item | Why it matters |
|------|----------------|
| **Definition** | Important.<br>Second line. |

> **Note**: Use tokens.

\`\`\`python
@csrf_protect
def transfer(request):
    pass
\`\`\``);

    expect(html).toContain("<h2>CSRF Primer</h2>");
    expect(html).toContain("<table>");
    expect(html).toContain("<strong>Definition</strong>");
    expect(html).toContain("<br>");
    expect(html).toContain("<blockquote>");
    expect(html).toContain("<pre><code");
    expect(html).not.toContain("## CSRF");
    expect(html).not.toContain("**Definition**");
  });
});

describe("link previews", () => {
  it("extracts unique safe links up to the configured limit", () => {
    expect(
      extractLinks(
        "https://example.com and [YouTube](https://youtu.be/dQw4w9WgXcQ) https://example.com",
        2,
      ),
    ).toEqual(["https://example.com/", "https://youtu.be/dQw4w9WgXcQ"]);
  });

  it("recognizes supported YouTube URL forms", () => {
    expect(youtubeVideoId("https://youtu.be/dQw4w9WgXcQ")).toBe("dQw4w9WgXcQ");
    expect(youtubeVideoId("https://www.youtube.com/watch?v=dQw4w9WgXcQ")).toBe(
      "dQw4w9WgXcQ",
    );
    expect(youtubeVideoId("https://example.com/video")).toBeUndefined();
  });
});
