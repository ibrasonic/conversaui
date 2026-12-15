export function matchesShortcut(
  event: KeyboardEvent,
  shortcut: string | null,
): boolean {
  if (!shortcut) return false;

  const parts = shortcut
    .toLowerCase()
    .split("+")
    .map((part) => part.trim());
  const key = parts.at(-1);
  const modifiers = new Set(parts.slice(0, -1));
  const expectedControl = modifiers.has("control") || modifiers.has("ctrl");
  const expectedCode = key?.match(/^[a-z]$/)
    ? `key${key}`
    : key?.match(/^[0-9]$/)
      ? `digit${key}`
      : key;
  const keyMatches =
    event.key.toLowerCase() === key ||
    (Boolean(expectedCode) && event.code.toLowerCase() === expectedCode);

  return (
    keyMatches &&
    event.altKey === modifiers.has("alt") &&
    event.ctrlKey === expectedControl &&
    event.metaKey === modifiers.has("meta") &&
    event.shiftKey === modifiers.has("shift")
  );
}

export function ariaShortcut(shortcut: string | null): string | undefined {
  if (!shortcut) return undefined;
  return shortcut.replace(/\bCtrl\b/i, "Control");
}

export function describeShortcut(shortcut: string | null): string | undefined {
  const normalized = ariaShortcut(shortcut);
  if (!normalized) return undefined;
  return normalized
    .split("+")
    .map((part) => part.trim())
    .join(" plus ");
}
