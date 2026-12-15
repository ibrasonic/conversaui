import { afterEach, describe, expect, it, vi } from "vitest";

import { SoundPlayer } from "./sound";

describe("SoundPlayer", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("uses the configured recording sound and volume", () => {
    const instances: FakeAudio[] = [];

    class FakeAudio {
      preload = "";
      volume = 1;
      currentTime = 0;
      play = vi.fn().mockResolvedValue(undefined);

      constructor(readonly src: string) {
        instances.push(this);
      }
    }

    vi.stubGlobal("Audio", FakeAudio);
    const sounds = new SoundPlayer({
      recording_start: { url: "/start.mp3", volume: 0.35 },
    });

    sounds.play("recording_start");

    expect(instances).toHaveLength(1);
    expect(instances[0]?.src).toBe("/start.mp3");
    expect(instances[0]?.volume).toBe(0.35);
    expect(instances[0]?.play).toHaveBeenCalledOnce();
  });
});
