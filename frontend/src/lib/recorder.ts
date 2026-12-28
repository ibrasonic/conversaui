export class VoiceRecorder {
  private recorder?: MediaRecorder;
  private stream?: MediaStream;
  private chunks: Blob[] = [];

  async start(mimeTypes: string[]): Promise<void> {
    if (!navigator.mediaDevices?.getUserMedia) {
      throw new Error("This browser does not support microphone recording.");
    }
    if (typeof MediaRecorder === "undefined") {
      throw new Error("This browser does not support audio recording.");
    }

    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mimeType = mimeTypes.find((type) =>
      MediaRecorder.isTypeSupported(type),
    );
    this.recorder = new MediaRecorder(
      this.stream,
      mimeType ? { mimeType } : undefined,
    );
    this.chunks = [];
    this.recorder.addEventListener("dataavailable", (event) => {
      if (event.data.size) this.chunks.push(event.data);
    });
    this.recorder.start();
  }

  async stop(): Promise<Blob> {
    if (!this.recorder || this.recorder.state === "inactive") {
      throw new Error("No voice recording is active.");
    }

    const recorder = this.recorder;
    const recording = new Promise<Blob>((resolve) => {
      recorder.addEventListener(
        "stop",
        () => {
          resolve(
            new Blob(this.chunks, { type: recorder.mimeType || "audio/webm" }),
          );
        },
        { once: true },
      );
    });
    recorder.stop();
    this.stopTracks();
    return recording;
  }

  pause(): void {
    if (!this.recorder || this.recorder.state !== "recording") {
      throw new Error("No voice recording is active.");
    }
    this.recorder.pause();
  }

  resume(): void {
    if (!this.recorder || this.recorder.state !== "paused") {
      throw new Error("The voice recording is not paused.");
    }
    this.recorder.resume();
  }

  cancel(): void {
    if (this.recorder && this.recorder.state !== "inactive") {
      this.recorder.stop();
    }
    this.stopTracks();
    this.chunks = [];
  }

  private stopTracks(): void {
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = undefined;
  }
}
