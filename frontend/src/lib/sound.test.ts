import { afterEach, describe, expect, it, vi } from "vitest";

import { SoundPlayer } from "./sound";

describe("SoundPlayer", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("uses the configured recording sound and volume", async () => {
    const instances: FakeAudio[] = [];

    class FakeAudio {
      preload = "";
      volume = 1;
      muted = false;
      currentTime = 0;
      play = vi.fn().mockResolvedValue(undefined);
      pause = vi.fn();

      constructor(readonly src: string) {
        instances.push(this);
      }
    }

    vi.stubGlobal("Audio", FakeAudio);
    const sounds = new SoundPlayer({
      recording_start: { url: "/start.mp3", volume: 0.35 },
    });

    await sounds.play("recording_start");

    expect(instances).toHaveLength(1);
    expect(instances[0]?.src).toBe("/start.mp3");
    expect(instances[0]?.volume).toBe(0.35);
    expect(instances[0]?.play).toHaveBeenCalledOnce();
  });

  it("unlocks sounds during a gesture and prevents effects from overlapping", async () => {
    const instances: FakeAudio[] = [];

    class FakeAudio {
      preload = "";
      volume = 1;
      muted = false;
      currentTime = 0;
      play = vi.fn().mockResolvedValue(undefined);
      pause = vi.fn();

      constructor(readonly src: string) {
        instances.push(this);
      }
    }

    vi.stubGlobal("Audio", FakeAudio);
    const sounds = new SoundPlayer({
      recording_start: { url: "/start.mp3", volume: 0.35 },
      recording_stop: { url: "/stop.mp3", volume: 0.8 },
    });

    sounds.unlock();
    await Promise.resolve();

    expect(instances.every((audio) => !audio.muted)).toBe(true);
    expect(
      instances.every((audio) => audio.pause.mock.calls.length === 1),
    ).toBe(true);

    await sounds.play("recording_start");
    await sounds.play("recording_stop");

    expect(instances[0]?.pause).toHaveBeenCalledTimes(2);
    expect(instances[0]?.currentTime).toBe(0);
    expect(instances[1]?.play).toHaveBeenCalledTimes(2);
  });

  it("waits for the complete recording cue before resolving", async () => {
    const listeners = new Map<string, EventListener>();

    class FakeAudio {
      preload = "";
      volume = 1;
      muted = false;
      currentTime = 0;
      duration = 0.4;
      play = vi.fn().mockResolvedValue(undefined);
      pause = vi.fn();

      constructor(readonly src: string) {}

      addEventListener(type: string, listener: EventListener): void {
        listeners.set(type, listener);
      }

      removeEventListener(type: string): void {
        listeners.delete(type);
      }
    }

    vi.stubGlobal("Audio", FakeAudio);
    const sounds = new SoundPlayer({
      recording_start: { url: "/start.mp3", volume: 0.35 },
    });
    let completed = false;

    const playback = sounds.playToEnd("recording_start").then(() => {
      completed = true;
    });
    await Promise.resolve();
    expect(completed).toBe(false);

    listeners.get("ended")?.(new Event("ended"));
    await playback;

    expect(completed).toBe(true);
  });
});
