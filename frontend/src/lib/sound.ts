import type { SoundConfig } from "./types";

export class SoundPlayer {
  private readonly players = new Map<string, HTMLAudioElement>();
  private muted = false;

  constructor(sounds: Record<string, SoundConfig>) {
    for (const [name, config] of Object.entries(sounds)) {
      const audio = new Audio(config.url);
      audio.preload = "auto";
      audio.volume = config.volume;
      this.players.set(name, audio);
    }
  }

  setMuted(muted: boolean): void {
    this.muted = muted;
  }

  play(name: string): void {
    const audio = this.players.get(name);
    if (!audio || this.muted) return;
    audio.currentTime = 0;
    void audio.play().catch((error: unknown) => {
      console.warn(`ConversaUI could not play the ${name} sound.`, error);
    });
  }
}
