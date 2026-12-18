import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("keeps focus and announces a completed response", async ({ page }) => {
  await page.goto("/");
  const composer = page.getByRole("textbox", { name: "Message" });
  await expect(page.locator(".transcript")).toHaveAttribute("aria-live", "off");
  await page.evaluate(() => {
    const announcements: string[] = [];
    const liveRegion = document.querySelector('[role="status"]');
    if (!liveRegion)
      throw new Error("Message announcement region was not found.");
    new MutationObserver(() => {
      const message = liveRegion.textContent?.trim();
      if (message) announcements.push(message);
    }).observe(liveRegion, {
      childList: true,
      characterData: true,
      subtree: true,
    });
    (
      window as typeof window & { messageAnnouncements: string[] }
    ).messageAnnouncements = announcements;
  });

  await composer.fill("Hello");
  await page.getByRole("button", { name: "Send message" }).click();

  await expect(
    page.getByText("You said: Hello", { exact: true }),
  ).toBeVisible();
  await expect(composer).toBeFocused();
  await expect
    .poll(() =>
      page.evaluate(
        () =>
          (
            window as typeof window & {
              messageAnnouncements: string[];
            }
          ).messageAnnouncements,
      ),
    )
    .toEqual(["You: Hello", "My assistant: You said: Hello"]);
  await expect(page.getByRole("status")).toBeEmpty({ timeout: 3000 });
  await expect(page.locator("#composer-help")).toBeHidden();
  await expect(page.locator("[data-ui-status]")).toHaveAttribute(
    "aria-hidden",
    "true",
  );
  await expect(composer).toHaveAccessibleDescription(
    /Press Enter to send\. Press Shift and Enter for a new line\./,
  );
});

test("does not steal focus from the message list when a response completes", async ({
  page,
}) => {
  let releaseRequest: () => void = () => undefined;
  let markRequestStarted: () => void = () => undefined;
  const requestGate = new Promise<void>((resolve) => {
    releaseRequest = resolve;
  });
  const requestStarted = new Promise<void>((resolve) => {
    markRequestStarted = resolve;
  });
  await page.route("**/api/chat", async (route) => {
    markRequestStarted();
    await requestGate;
    await route.continue();
  });
  await page.goto("/");

  const composer = page.getByRole("textbox", { name: "Message" });
  await composer.fill("Keep my focus");
  await page.getByRole("button", { name: "Send message" }).click();
  await requestStarted;

  await page.keyboard.press("Alt+2");
  const userMessage = page.locator('[data-message-index="0"]');
  await expect(userMessage).toBeFocused();

  releaseRequest();
  await expect(
    page.getByText("You said: Keep my focus", { exact: true }),
  ).toBeVisible();
  await expect(userMessage).toBeFocused();
});

test("copies each text message without replacing the message announcement", async ({
  context,
  page,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/");
  await page.getByRole("textbox", { name: "Message" }).fill("Copy this");
  await page.getByRole("button", { name: "Send message" }).click();
  await page.getByText("You said: Copy this", { exact: true }).waitFor();

  const copyButtons = page.getByRole("button", { name: "Copy message" });
  await expect(copyButtons).toHaveCount(2);
  await expect(page.getByRole("status")).toBeEmpty({ timeout: 3000 });
  await copyButtons.last().click();

  await expect(page.locator("[data-ui-status]")).toHaveText("Message copied.");
  await expect(page.getByRole("status")).toBeEmpty();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    "You said: Copy this",
  );
});

test("selects, removes, and sends safe attachments with Alt+A", async ({
  page,
}) => {
  await page.goto("/");
  const attachButton = page.getByRole("button", { name: "Attach files" });
  await expect(attachButton).toHaveAccessibleDescription(
    /Keyboard shortcut: Alt plus A\./,
  );

  const chooserPromise = page.waitForEvent("filechooser");
  await page.keyboard.press("Alt+A");
  const chooser = await chooserPromise;
  await chooser.setFiles([
    {
      name: "lesson.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("Accessible lesson"),
    },
    {
      name: "diagram.png",
      mimeType: "image/png",
      buffer: Buffer.from("\x89PNG\r\n\x1a\nimage", "binary"),
    },
    {
      name: "remove.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("remove me"),
    },
  ]);

  const selected = page.getByRole("list", {
    name: "Selected attachments",
  });
  await expect(selected.getByText("lesson.txt")).toBeVisible();
  await expect(selected.getByText("diagram.png")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Remove attachment: lesson.txt" }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Remove attachment: remove.txt" })
    .click();
  await expect(selected.getByText("remove.txt")).toHaveCount(0);

  await page.getByRole("button", { name: "Send message" }).click();

  await expect(
    page.getByText("Received lesson.txt, diagram.png (30 bytes)", {
      exact: true,
    }),
  ).toBeVisible();
  const sentAttachments = page.getByRole("list", { name: "Attachments" });
  await expect(sentAttachments.getByText("lesson.txt")).toBeVisible();
  await expect(sentAttachments.getByText("diagram.png")).toBeVisible();
  const imagePreview = page.getByRole("button", {
    name: "Preview file: diagram.png",
  });
  await expect(imagePreview.first()).toBeVisible();
  await expect(page.locator('img[src^="blob:"]')).toHaveCount(1);
  await imagePreview.first().click();
  await expect(page.getByRole("dialog", { name: "diagram.png" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog", { name: "diagram.png" })).toHaveCount(
    0,
  );
  await expect(imagePreview.first()).toBeFocused();
  const sentDownload = page.getByRole("button", {
    name: "Download file: lesson.txt",
  });
  await expect(sentDownload).toBeVisible();
  const sentDownloadPromise = page.waitForEvent("download");
  await sentDownload.click();
  expect((await sentDownloadPromise).suggestedFilename()).toBe("lesson.txt");

  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});

test("renders model Markdown as clean accessible content and safe links", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("textbox", { name: "Message" })
    .fill(
      "# Course\n\n**Accessible AI**\n\nhttps://example.com\n\nhttps://youtu.be/dQw4w9WgXcQ",
    );
  await page.getByRole("button", { name: "Send message" }).click();

  const assistantMessage = page.locator(".message").last();
  await expect(
    assistantMessage.getByRole("heading", { name: "Course" }),
  ).toBeVisible();
  await expect(assistantMessage.getByText("Accessible AI")).toHaveCount(1);
  await expect(
    assistantMessage.getByRole("link", { name: "https://example.com" }),
  ).toHaveAttribute("rel", "noopener noreferrer");
  await expect(
    assistantMessage.getByRole("button", { name: /Load video/ }),
  ).toBeVisible();
  await expect(assistantMessage.locator("iframe")).toHaveCount(0);

  await assistantMessage.getByRole("button", { name: /Load video/ }).click();
  await expect(assistantMessage.locator("iframe")).toHaveAttribute(
    "src",
    /youtube-nocookie\.com/,
  );
});

test("displays and downloads a temporary assistant file", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: "Message" }).fill("Send a file");
  await page.getByRole("button", { name: "Send message" }).click();

  await expect(page.getByText("Assistant note", { exact: true })).toBeVisible();
  const download = page.getByRole("button", {
    name: "Download file: assistant-note.txt",
  });
  await expect(download).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await download.click();
  const file = await downloadPromise;
  expect(file.suggestedFilename()).toBe("assistant-note.txt");
  const stream = await file.createReadStream();
  const chunks: Buffer[] = [];
  for await (const chunk of stream) chunks.push(Buffer.from(chunk));
  expect(Buffer.concat(chunks).toString()).toBe("Temporary assistant file");
});

test("opens a single video from the focused message and focuses its controls", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(document, "fullscreenElement", {
      configurable: true,
      writable: true,
      value: null,
    });
    HTMLElement.prototype.requestFullscreen =
      function requestFullscreen(): Promise<void> {
        Object.defineProperty(document, "fullscreenElement", {
          configurable: true,
          writable: true,
          value: this,
        });
        document.dispatchEvent(new Event("fullscreenchange"));
        return Promise.resolve();
      };
    document.exitFullscreen = function exitFullscreen(): Promise<void> {
      Object.defineProperty(document, "fullscreenElement", {
        configurable: true,
        writable: true,
        value: null,
      });
      document.dispatchEvent(new Event("fullscreenchange"));
      return Promise.resolve();
    };
  });
  await page.goto("/");
  const chooserPromise = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Attach files" }).click();
  const chooser = await chooserPromise;
  await chooser.setFiles({
    name: "lesson.webm",
    mimeType: "video/webm",
    buffer: Buffer.from([0x1a, 0x45, 0xdf, 0xa3, 0x01, 0x02]),
  });
  await page.getByRole("button", { name: "Send message" }).click();

  const sentMessage = page.locator('[data-message-index="0"]');
  await sentMessage.focus();
  await expect(sentMessage).toHaveAccessibleName(
    /Press Enter to preview lesson\.webm\./,
  );
  await page.keyboard.press("Enter");

  const dialog = page.getByRole("dialog", { name: "lesson.webm" });
  await expect(dialog).toBeVisible();
  await expect(
    dialog.getByRole("application", { name: "Video player: lesson.webm" }),
  ).toHaveAccessibleDescription(
    "Space plays or pauses. Left and Right Arrow seek 5 seconds. Up and Down Arrow change volume. M mutes or unmutes. Enter toggles full screen. Escape closes the viewer.",
  );
  const video = dialog.locator("video");
  const playButton = dialog.getByRole("button", { name: "Play video" });
  await expect(playButton).toBeFocused();
  await video.evaluate((element) => {
    Object.defineProperty(element, "duration", {
      configurable: true,
      value: 60,
    });
    element.currentTime = 10;
  });
  await page.keyboard.press("ArrowRight");
  await expect
    .poll(() => video.evaluate((element) => element.currentTime))
    .toBe(15);
  await page.keyboard.press("ArrowLeft");
  await expect
    .poll(() => video.evaluate((element) => element.currentTime))
    .toBe(10);
  await page.keyboard.press("m");
  await expect(
    dialog.getByRole("button", { name: "Unmute video" }),
  ).toBeVisible();
  await video.evaluate((element) => {
    element.volume = 0.5;
  });
  await page.keyboard.press("ArrowUp");
  await expect
    .poll(() => video.evaluate((element) => element.volume))
    .toBeCloseTo(0.6);
  await page.keyboard.press("ArrowDown");
  await expect
    .poll(() => video.evaluate((element) => element.volume))
    .toBeCloseTo(0.5);
  await page.keyboard.press("Enter");
  await expect(
    dialog.getByRole("button", { name: "Exit video full screen" }),
  ).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(
    dialog.getByRole("button", { name: "Enter video full screen" }),
  ).toBeVisible();
  await page.evaluate(() => {
    const app = document.querySelector<HTMLElement>(".app-shell");
    app?.setAttribute("tabindex", "-1");
    app?.focus();
  });
  await expect(playButton).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(sentMessage).toBeFocused();
});

test("opens the only unique link when its message is focused", async ({
  context,
  page,
}) => {
  await context.route("https://example.com/**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "text/html",
      body: "<title>Example destination</title>",
    });
  });
  await page.goto("/");
  await page
    .getByRole("textbox", { name: "Message" })
    .fill("https://example.com/");
  await page.getByRole("button", { name: "Send message" }).click();

  const sentMessage = page.locator('[data-message-index="0"]');
  await sentMessage.focus();
  const popupPromise = page.waitForEvent("popup");
  await page.keyboard.press("Enter");
  const popup = await popupPromise;
  await expect(popup).toHaveURL("https://example.com/");
  await popup.close();
});

test("rejects unsupported attachments before upload", async ({ page }) => {
  await page.goto("/");
  const chooserPromise = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Attach files" }).click();
  const chooser = await chooserPromise;
  await chooser.setFiles({
    name: "unsafe.html",
    mimeType: "text/html",
    buffer: Buffer.from("<script>alert('unsafe')</script>"),
  });

  await expect(page.getByRole("alert")).toContainText(
    "unsafe.html is not a supported attachment type.",
  );
  await expect(
    page.getByRole("list", { name: "Selected attachments" }),
  ).toHaveCount(0);
});

test("sends and displays a voice note with a keyboard shortcut", async ({
  page,
}) => {
  await page.addInitScript(() => {
    class FakeMediaRecorder {
      static isTypeSupported(): boolean {
        return true;
      }

      state = "inactive";
      mimeType = "audio/webm";
      private listeners = new Map<string, EventListener[]>();

      addEventListener(type: string, listener: EventListener): void {
        const listeners = this.listeners.get(type) ?? [];
        listeners.push(listener);
        this.listeners.set(type, listeners);
      }

      start(): void {
        this.state = "recording";
      }

      stop(): void {
        this.state = "inactive";
        const dataEvent = new Event("dataavailable") as Event & { data: Blob };
        dataEvent.data = new Blob(["voice"], { type: "audio/webm" });
        for (const listener of this.listeners.get("dataavailable") ?? []) {
          listener(dataEvent);
        }
        for (const listener of this.listeners.get("stop") ?? []) {
          listener(new Event("stop"));
        }
      }
    }

    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: async () => ({
          getTracks: () => [{ stop: () => undefined }],
        }),
      },
    });
    Object.defineProperty(window, "MediaRecorder", {
      configurable: true,
      value: FakeMediaRecorder,
    });
    (window as typeof window & { playedSounds: string[] }).playedSounds = [];
    HTMLMediaElement.prototype.play = function play(): Promise<void> {
      (window as typeof window & { playedSounds: string[] }).playedSounds.push(
        this.src,
      );
      return Promise.resolve();
    };
  });
  await page.goto("/");

  await expect(
    page.getByRole("button", { name: "Start voice recording" }),
  ).toHaveAccessibleDescription("Keyboard shortcut: Alt plus R.");
  await expect(page.locator("[aria-keyshortcuts]")).toHaveCount(0);
  await expect(
    page.getByText("Keyboard shortcut: Alt plus R.", { exact: true }),
  ).toBeHidden();
  await page.keyboard.press("Alt+R");
  await expect(page.locator("[data-ui-status]")).toHaveText(
    "Recording started.",
  );
  await page.keyboard.press("Alt+R");

  const audioPlayers = page.locator("audio");
  await expect(audioPlayers).toHaveCount(2);
  await expect(audioPlayers.nth(1)).toHaveAttribute(
    "aria-label",
    "Assistant voice reply from My assistant",
  );
  await expect(
    page.getByText("Recorded voice note", { exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByText("Echoed a 5 byte voice note", { exact: true }),
  ).toHaveCount(0);
  await expect(page.getByRole("textbox", { name: "Message" })).toBeFocused();
  await expect(page.getByRole("button", { name: "Copy message" })).toHaveCount(
    0,
  );
  await expect(page.getByRole("status")).toHaveText(
    "My assistant: Echoed a 5 byte voice note",
  );
  const playedSounds = await page.evaluate(
    () => (window as typeof window & { playedSounds: string[] }).playedSounds,
  );
  expect(
    playedSounds.filter((url) => url.includes("recording_stop")),
  ).toHaveLength(1);
  expect(
    playedSounds.filter((url) => url.includes("/api/audio-output/")),
  ).toHaveLength(1);
  expect(playedSounds.some((url) => url.includes("sound-sent"))).toBe(false);

  await page.keyboard.press("Alt+2");
  const focusedVoiceMessage = page.locator("[data-message-index]").last();
  await expect(focusedVoiceMessage).toBeFocused();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Space");
  const soundsAfterKeyboardPlayback = await page.evaluate(
    () => (window as typeof window & { playedSounds: string[] }).playedSounds,
  );
  expect(
    soundsAfterKeyboardPlayback.filter((url) =>
      url.includes("/api/audio-output/"),
    ),
  ).toHaveLength(3);
});

test("navigates backend history, messages, and editor with shortcuts", async ({
  page,
}) => {
  await page.goto("/");
  const composer = page.getByRole("textbox", { name: "Message" });
  const history = page.getByRole("combobox", { name: "Chat history" });
  await expect(history).toBeVisible();
  await expect(history).toHaveAccessibleDescription(
    "Keyboard shortcut: Alt plus 1.",
  );
  await expect(composer).toHaveAccessibleDescription(
    /Keyboard shortcut: Alt plus E\./,
  );

  await composer.focus();
  await page.keyboard.press("Alt+1");
  await expect(history).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await expect(history).toHaveValue("accessibility");
  await expect(
    page.getByText("How do keyboard shortcuts work?", { exact: true }),
  ).toBeVisible();
  await page.keyboard.press("Enter");

  await expect(composer).toBeFocused();

  await page.keyboard.press("Alt+2");
  await expect(
    page.getByRole("list", { name: "Conversation", exact: true }),
  ).toHaveAccessibleDescription("Keyboard shortcut: Alt plus 2.");
  const messageItems = page.locator("[data-message-index]");
  const currentMessage = page.locator("[data-message-index]").last();
  await expect(currentMessage).toBeFocused();
  await page.keyboard.press("ArrowUp");
  await expect(page.locator("[data-message-index]").first()).toBeFocused();

  await page.keyboard.press("Alt+E");
  await expect(composer).toBeFocused();
  await expect(messageItems).toHaveCount(2);
});

test("has no automatically detectable accessibility violations", async ({
  page,
}) => {
  await page.goto("/");

  const results = await new AxeBuilder({ page }).analyze();

  expect(results.violations).toEqual([]);
});

test("keeps the complete composer visible on a mobile viewport", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  await expect(page.getByRole("textbox", { name: "Message" })).toBeInViewport();
  await expect(
    page.getByRole("button", { name: "Send message" }),
  ).toBeInViewport();
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
});

test("limits the composer to the configured character count", async ({
  page,
}) => {
  await page.route("**/api/config", async (route) => {
    const response = await route.fetch();
    const config = (await response.json()) as Record<string, unknown>;
    await route.fulfill({
      response,
      json: {
        ...config,
        messageInput: {
          maxLength: 10,
          showCharacterCount: false,
        },
      },
    });
  });
  await page.goto("/");

  const composer = page.getByRole("textbox", { name: "Message" });
  await composer.fill("1234567890EXTRA");

  await expect(composer).toHaveValue("1234567890");
  await expect(page.getByText("10 / 10 characters")).toHaveCount(0);
  await expect(composer).toHaveAccessibleDescription(
    /You can enter up to 10 characters\./,
  );
  await page.getByRole("button", { name: "Send message" }).click();
  await expect(
    page.getByText("You said: 1234567890", { exact: true }),
  ).toBeVisible();
});

test("validates and securely submits an accessible form message", async ({
  page,
}) => {
  let submittedBody: unknown;
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().includes("/api/forms/")) {
      submittedBody = request.postDataJSON();
    }
  });
  await page.goto("/");
  await page
    .getByRole("textbox", { name: "Message" })
    .fill("Register for a course");
  await page.getByRole("button", { name: "Send message" }).click();

  const form = page.getByRole("form", { name: "Register for the course" });
  await expect(form).toBeVisible();
  await expect(
    form.getByText(
      "Your answers are sent directly to the application, not to the AI.",
    ),
  ).toBeVisible();

  await form.getByRole("button", { name: "Send registration" }).click();
  const fullName = form.getByRole("textbox", { name: /Full name/ });
  await expect(fullName).toBeFocused();
  await expect(form.getByText("This field is required.")).toHaveCount(3);
  await expect(form.getByText("Choose an option.")).toBeVisible();
  await expect(form.getByText("This confirmation is required.")).toBeVisible();

  await fullName.fill("A");
  await form.getByRole("textbox", { name: /Email address/ }).fill("invalid");
  await form
    .getByRole("combobox", { name: /Experience level/ })
    .selectOption("beginner");
  await form
    .getByRole("textbox", { name: /What would you like to learn/ })
    .fill("short");
  await form
    .getByRole("checkbox", {
      name: /I agree to be contacted about this course/,
    })
    .check();
  await form.getByRole("button", { name: "Send registration" }).click();

  await expect(fullName).toBeFocused();
  await expect(form.getByText("Enter at least 2 characters.")).toBeVisible();
  await expect(form.getByText("Enter a valid email address.")).toBeVisible();
  await expect(form.getByText("Enter at least 10 characters.")).toBeVisible();

  await fullName.fill("Learner Name");
  await form
    .getByRole("textbox", { name: /Email address/ })
    .fill("learner@example.com");
  await form
    .getByRole("textbox", { name: /What would you like to learn/ })
    .fill("I want to learn how to build safe AI agents.");
  await form.getByRole("button", { name: "Send registration" }).click();

  const success = page.getByRole("status").filter({
    hasText: "Registration sent.",
  });
  await expect(success).toBeVisible();
  await expect(success).toBeFocused();
  await expect(
    page.getByText(
      "Your registration was received securely. The submitted values were not added to the AI conversation.",
      { exact: true },
    ),
  ).toBeVisible();
  expect(submittedBody).toEqual({
    values: {
      full_name: "Learner Name",
      email: "learner@example.com",
      experience: "beginner",
      goals: "I want to learn how to build safe AI agents.",
      consent: true,
    },
  });
  expect(JSON.stringify(submittedBody)).not.toContain("history");
  await expect(page.getByText("learner@example.com")).toHaveCount(0);

  const accessibilityScanResults = await new AxeBuilder({ page })
    .include(".message")
    .analyze();
  expect(accessibilityScanResults.violations).toEqual([]);
});

test("shows a customer-safe message without exposing backend errors", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: "Message" }).fill("Backend error");
  await page.getByRole("button", { name: "Send message" }).click();

  const alert = page.getByRole("alert");
  await expect(alert).toContainText("We're sorry—something went wrong.");
  await expect(alert).toContainText(
    "We couldn't complete your request right now. The issue has been recorded for the team. Please try again soon.",
  );
  await expect(
    page.getByText("Provider account internal diagnostic must stay private"),
  ).toHaveCount(0);
});

test("disables decorative motion when reduced motion is requested", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");

  const duration = await page
    .locator(".empty-state-icon")
    .evaluate((element) => getComputedStyle(element).animationDuration);
  const durationMilliseconds = duration.endsWith("ms")
    ? Number.parseFloat(duration)
    : Number.parseFloat(duration) * 1000;

  expect(durationMilliseconds).toBeLessThanOrEqual(0.01);
});
