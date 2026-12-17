export function triggerSafeDownload(url: string, filename: string): void {
  const parsed = new URL(url, window.location.href);
  const isBlob = parsed.protocol === "blob:";
  const isSameOriginHttp =
    ["http:", "https:"].includes(parsed.protocol) &&
    parsed.origin === window.location.origin;
  if (!isBlob && !isSameOriginHttp) {
    throw new Error("Downloads must use a browser file or same-origin URL.");
  }

  const link = document.createElement("a");
  link.href = parsed.href;
  link.download = safeDownloadName(filename);
  link.rel = "noopener";
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
}

export function safeDownloadName(filename: string): string {
  const leaf = filename.replaceAll("\\", "/").split("/").at(-1) ?? "";
  const safe = Array.from(leaf)
    .filter((character) => {
      const codePoint = character.codePointAt(0) ?? 0;
      return codePoint >= 32 && codePoint !== 127;
    })
    .join("")
    .trim()
    .replace(/^\.+|\.+$/g, "")
    .slice(0, 255);
  return safe || "download";
}
