import type { SoundConfig } from "./types";

export class SoundPlayer {
  private readonly players = new Map<string, HTMLAudioElement>();
  private muted = false;
  private unlocked = false;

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

  unlock(): void {
    if (this.unlocked) return;
    this.unlocked = true;
    for (const [name, audio] of this.players) {
      audio.muted = true;
      void audio
        .play()
        .then(() => {
          audio.pause();
          audio.currentTime = 0;
          audio.muted = false;
        })
        .catch((error: unknown) => {
          audio.muted = false;
          this.unlocked = false;
          console.warn(`ConversaUI could not unlock the ${name} sound.`, error);
        });
    }
  }

  async play(name: string): Promise<void> {
    const audio = this.players.get(name);
    if (!audio || this.muted) return;
    for (const player of this.players.values()) {
      if (player === audio) continue;
      player.pause();
      player.currentTime = 0;
    }
    audio.currentTime = 0;
    await audio.play().catch((error: unknown) => {
      console.warn(`ConversaUI could not play the ${name} sound.`, error);
    });
  }
}
