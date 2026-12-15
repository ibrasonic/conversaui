import { describe, expect, it } from "vitest";

import { ariaShortcut, describeShortcut, matchesShortcut } from "./shortcuts";

function keyboardEvent(
  key: string,
  options: KeyboardEventInit = {},
): KeyboardEvent {
  return new KeyboardEvent("keydown", { key, ...options });
}

describe("keyboard shortcuts", () => {
  it("matches exact modifier combinations", () => {
    expect(matchesShortcut(keyboardEvent("r", { altKey: true }), "Alt+R")).toBe(
      true,
    );
    expect(matchesShortcut(keyboardEvent("r"), "Alt+R")).toBe(false);
    expect(
      matchesShortcut(
        keyboardEvent("c", { ctrlKey: true, shiftKey: true }),
        "Control+Shift+C",
      ),
    ).toBe(true);
  });

  it("uses the physical key when a modifier or keyboard layout changes the character", () => {
    expect(
      matchesShortcut(
        keyboardEvent("®", { altKey: true, code: "KeyR" }),
        "Alt+R",
      ),
    ).toBe(true);
    expect(
      matchesShortcut(
        keyboardEvent("١", { altKey: true, code: "Digit1" }),
        "Alt+1",
      ),
    ).toBe(true);
  });

  it("normalizes Ctrl for aria-keyshortcuts", () => {
    expect(ariaShortcut("Ctrl+Enter")).toBe("Control+Enter");
    expect(ariaShortcut(null)).toBeUndefined();
  });

  it("formats shortcuts for clear screen-reader speech", () => {
    expect(describeShortcut("Alt+1")).toBe("Alt plus 1");
    expect(describeShortcut("Ctrl+Shift+C")).toBe("Control plus Shift plus C");
    expect(describeShortcut(null)).toBeUndefined();
  });
});
