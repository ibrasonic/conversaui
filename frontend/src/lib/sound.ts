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
    this.preparePlayer(audio);
    await audio.play().catch((error: unknown) => {
      console.warn(`ConversaUI could not play the ${name} sound.`, error);
    });
  }

  async playToEnd(name: string): Promise<void> {
    const audio = this.players.get(name);
    if (!audio || this.muted) return;
    this.preparePlayer(audio);

    await new Promise<void>((resolve) => {
      let timeout: ReturnType<typeof setTimeout>;
      const finish = (): void => {
        clearTimeout(timeout);
        audio.removeEventListener("ended", finish);
        audio.removeEventListener("error", finish);
        resolve();
      };
      audio.addEventListener("ended", finish);
      audio.addEventListener("error", finish);
      const durationMilliseconds =
        Number.isFinite(audio.duration) && audio.duration > 0
          ? Math.ceil(audio.duration * 1000) + 250
          : 5000;
      timeout = setTimeout(finish, durationMilliseconds);
      void audio.play().catch((error: unknown) => {
        console.warn(`ConversaUI could not play the ${name} sound.`, error);
        finish();
      });
    });
  }

  private preparePlayer(audio: HTMLAudioElement): void {
    for (const player of this.players.values()) {
      if (player === audio) continue;
      player.pause();
      player.currentTime = 0;
    }
    audio.currentTime = 0;
  }
}
