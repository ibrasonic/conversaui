import { describe, expect, it, vi } from "vitest";

import { safeDownloadName, triggerSafeDownload } from "./download";

describe("safeDownloadName", () => {
  it("removes path components and control characters", () => {
    expect(safeDownloadName("../folder\\report\u0000.pdf")).toBe("report.pdf");
  });

  it("provides a safe fallback", () => {
    expect(safeDownloadName("...")).toBe("download");
  });
});

describe("triggerSafeDownload", () => {
  it("allows same-origin and browser blob downloads", () => {
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => undefined);

    triggerSafeDownload("/api/file-output/id?download=1", "../report.txt");
    triggerSafeDownload("blob:http://localhost/file-id", "image.png");

    expect(click).toHaveBeenCalledTimes(2);
    click.mockRestore();
  });

  it.each([
    "https://files.example.com/report.pdf",
    "data:text/plain,unsafe",
    "javascript:alert(1)",
  ])("rejects unsafe download URL %s", (url) => {
    expect(() => triggerSafeDownload(url, "report.pdf")).toThrow(
      "Downloads must use a browser file or same-origin URL.",
    );
  });
});
