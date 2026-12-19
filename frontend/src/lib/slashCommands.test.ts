import { describe, expect, it } from "vitest";

import { filterSlashCommands, moveSlashCommandIndex } from "./slashCommands";
import type { SlashCommandConfig } from "./types";

const commands: SlashCommandConfig[] = [
  { command: "/register", description: "Open registration" },
  { command: "/contact", description: "Contact the team" },
  { command: "/courses", description: "Explore courses" },
];

describe("filterSlashCommands", () => {
  it("shows all commands for a slash and filters case-insensitively", () => {
    expect(filterSlashCommands(commands, "/")).toEqual(commands);
    expect(filterSlashCommands(commands, "/CO")).toEqual([
      commands[1],
      commands[2],
    ]);
  });

  it("does not treat normal, spaced, or multiline drafts as slash queries", () => {
    expect(filterSlashCommands(commands, "")).toEqual([]);
    expect(filterSlashCommands(commands, "show /courses")).toEqual([]);
    expect(filterSlashCommands(commands, "/courses now")).toEqual([]);
    expect(filterSlashCommands(commands, "/courses\n")).toEqual([]);
  });
});

describe("moveSlashCommandIndex", () => {
  it("wraps in both directions", () => {
    expect(moveSlashCommandIndex(0, -1, 3)).toBe(2);
    expect(moveSlashCommandIndex(2, 1, 3)).toBe(0);
  });

  it("returns zero when no commands are available", () => {
    expect(moveSlashCommandIndex(4, 1, 0)).toBe(0);
  });
});
