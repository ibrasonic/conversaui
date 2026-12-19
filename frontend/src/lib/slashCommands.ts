import type { SlashCommandConfig } from "./types";

const SLASH_QUERY_PATTERN = /^\/[a-z0-9_-]*$/i;

export function filterSlashCommands(
  commands: SlashCommandConfig[],
  draft: string,
): SlashCommandConfig[] {
  if (!SLASH_QUERY_PATTERN.test(draft)) return [];
  const query = draft.toLocaleLowerCase();
  return commands.filter(({ command }) =>
    command.toLocaleLowerCase().startsWith(query),
  );
}

export function moveSlashCommandIndex(
  current: number,
  direction: 1 | -1,
  commandCount: number,
): number {
  if (commandCount <= 0) return 0;
  return (current + direction + commandCount) % commandCount;
}
