<script lang="ts">
  import {
    CalendarDays,
    CheckCircle2,
    CircleAlert,
    Cloud,
    Database,
    HardDrive,
    Link,
    LoaderCircle,
    Mail,
    MessageSquare,
    Notebook,
    Plug,
    ShieldCheck,
    Unplug,
    X,
  } from "@lucide/svelte";
  import { onDestroy, onMount, tick } from "svelte";

  import {
    disconnectConnector,
    getConnectorStatus,
    navigateToConnector,
  } from "./api";
  import type {
    ConnectorConfig,
    ConnectorIcon,
    ConnectorStatus,
    Labels,
  } from "./types";

  type DisplayState =
    ConnectorStatus["state"] | "loading" | "unavailable" | "disconnecting";

  interface DisplayStatus {
    state: DisplayState;
    accountLabel?: string;
  }

  let {
    providers,
    labels,
    onclose,
    onconnectedcountchange,
  }: {
    providers: ConnectorConfig[];
    labels: Labels;
    onclose: () => void;
    onconnectedcountchange: (count: number) => void;
  } = $props();

  const icons = {
    calendar: CalendarDays,
    cloud: Cloud,
    database: Database,
    drive: HardDrive,
    link: Link,
    mail: Mail,
    message: MessageSquare,
    notebook: Notebook,
    plug: Plug,
  } satisfies Record<ConnectorIcon, typeof Plug>;

  let dialog = $state<HTMLDialogElement>();
  let confirmationDialog = $state<HTMLDialogElement>();
  let connectorSelect = $state<HTMLSelectElement>();
  let disconnectButton = $state<HTMLButtonElement>();
  let cancelButton = $state<HTMLButtonElement>();
  let selectedId = $state("");
  let statuses = $state<Record<string, DisplayStatus>>({});
  let announcement = $state("");
  let confirmationOpen = $state(false);
  let confirmationError = $state("");
  let disconnecting = $state(false);
  const previousFocus = document.activeElement as HTMLElement | null;
  const selectedConnector = $derived(
    providers.find((provider) => provider.id === selectedId) ?? providers[0],
  );
  const selectedStatus = $derived.by<DisplayStatus>(() =>
    selectedConnector
      ? (statuses[selectedConnector.id] ?? { state: "loading" })
      : { state: "unavailable" },
  );
  const Icon = $derived(
    selectedConnector ? icons[selectedConnector.icon] : Plug,
  );

  onMount(async () => {
    selectedId = providers[0]?.id ?? "";
    dialog?.showModal();
    document.body.style.overflow = "hidden";
    await tick();
    connectorSelect?.focus();
    await Promise.all(providers.map(loadStatus));
  });

  onDestroy(() => {
    document.body.style.overflow = "";
    if (confirmationDialog?.open) confirmationDialog.close();
    if (dialog?.open) dialog.close();
    previousFocus?.focus();
  });

  async function loadStatus(connector: ConnectorConfig): Promise<void> {
    statuses = {
      ...statuses,
      [connector.id]: { state: "loading" },
    };
    try {
      const status = await getConnectorStatus(connector.statusEndpoint);
      statuses = { ...statuses, [connector.id]: status };
    } catch {
      statuses = {
        ...statuses,
        [connector.id]: { state: "unavailable" },
      };
    }
    updateConnectedCount();
  }

  function updateConnectedCount(): void {
    onconnectedcountchange(
      Object.values(statuses).filter(({ state }) => state === "connected")
        .length,
    );
  }

  function stateLabel(state: DisplayState): string {
    const values: Record<DisplayState, string> = {
      available: labels.statusAvailable,
      connected: labels.statusConnected,
      disconnected: labels.statusDisconnected,
      reconnect_required: labels.statusReconnectRequired,
      loading: labels.statusLoading,
      unavailable: labels.statusUnavailable,
      disconnecting: labels.statusDisconnecting,
    };
    return values[state];
  }

  function navigate(url: string): void {
    try {
      navigateToConnector(url);
    } catch {
      announcement = labels.backendError;
    }
  }

  async function openConfirmation(): Promise<void> {
    confirmationError = "";
    confirmationOpen = true;
    await tick();
    confirmationDialog?.showModal();
    cancelButton?.focus();
  }

  async function closeConfirmation(): Promise<void> {
    if (disconnecting) return;
    if (confirmationDialog?.open) confirmationDialog.close();
    confirmationOpen = false;
    confirmationError = "";
    await tick();
    disconnectButton?.focus();
  }

  async function confirmDisconnect(): Promise<void> {
    if (!selectedConnector?.disconnectEndpoint || disconnecting) {
      return;
    }
    disconnecting = true;
    try {
      const status = await disconnectConnector(
        selectedConnector.disconnectEndpoint,
      );
      statuses = { ...statuses, [selectedConnector.id]: status };
      disconnecting = false;
      confirmationDialog?.close();
      confirmationOpen = false;
      confirmationError = "";
      updateConnectedCount();
      announcement = `${selectedConnector.name}: ${labels.statusDisconnected}.`;
      await tick();
      connectorSelect?.focus();
    } catch {
      disconnecting = false;
      confirmationError = labels.backendError;
      await tick();
      cancelButton?.focus();
    }
  }
</script>

<dialog
  class="connector-dialog"
  aria-labelledby="connector-dialog-title"
  bind:this={dialog}
  oncancel={(event) => {
    event.preventDefault();
    if (!confirmationOpen) onclose();
  }}
  onclick={(event) => {
    if (event.target === dialog && !confirmationOpen) onclose();
  }}
>
  <div class="connector-dialog-surface">
    <header>
      <div>
        <span class="connector-dialog-eyebrow">Application connections</span>
        <h2 id="connector-dialog-title">{labels.connectors}</h2>
      </div>
      <button
        class="connector-close-button"
        type="button"
        aria-label={labels.closeConnectors}
        title={labels.closeConnectors}
        onclick={onclose}
      >
        <X aria-hidden="true" size={22} />
      </button>
    </header>

    <label class="connector-picker">
      <span>{labels.availableConnector}</span>
      <select bind:this={connectorSelect} bind:value={selectedId}>
        {#each providers as connector}
          <option value={connector.id}>{connector.name}</option>
        {/each}
      </select>
    </label>

    {#if selectedConnector}
      <section
        class="connector-details"
        aria-labelledby="selected-connector-title"
      >
        <div class="connector-identity">
          <span class="connector-icon" aria-hidden="true">
            <Icon size={28} strokeWidth={2} />
          </span>
          <div>
            <h3 id="selected-connector-title">{selectedConnector.name}</h3>
            <p>{selectedConnector.description}</p>
          </div>
        </div>

        <div
          class:connector-status-error={selectedStatus.state === "unavailable"}
          class:connector-status-success={selectedStatus.state === "connected"}
          class="connector-status"
          role="status"
          aria-live="polite"
        >
          {#if selectedStatus.state === "loading" || selectedStatus.state === "disconnecting"}
            <LoaderCircle class="status-spinner" aria-hidden="true" size={18} />
          {:else if selectedStatus.state === "connected"}
            <CheckCircle2 aria-hidden="true" size={18} />
          {:else if selectedStatus.state === "unavailable"}
            <CircleAlert aria-hidden="true" size={18} />
          {:else}
            <Plug aria-hidden="true" size={18} />
          {/if}
          <div>
            <strong>
              {labels.connectorStatus}: {stateLabel(selectedStatus.state)}
            </strong>
            {#if selectedStatus.accountLabel}
              <span>{selectedStatus.accountLabel}</span>
            {/if}
          </div>
          {#if selectedStatus.state === "unavailable"}
            <button
              type="button"
              onclick={() => void loadStatus(selectedConnector)}
            >
              {labels.tryAgain}
            </button>
          {/if}
        </div>

        {#if selectedConnector.capabilities.length}
          <div class="connector-capabilities">
            <h4>{labels.connectorCapabilities}</h4>
            <ul>
              {#each selectedConnector.capabilities as capability}
                <li>
                  <ShieldCheck aria-hidden="true" size={17} />
                  <span>
                    <strong>{capability.name}</strong>
                    {#if capability.description}
                      <span>{capability.description}</span>
                    {/if}
                    {#if capability.requiresConfirmation}
                      <small>{labels.confirmationRequired}</small>
                    {/if}
                  </span>
                </li>
              {/each}
            </ul>
          </div>
        {/if}

        <p class="connector-privacy">{selectedConnector.privacyNotice}</p>

        <div class="connector-actions">
          {#if selectedStatus.state === "connected"}
            {#if selectedConnector.manageUrl}
              <button
                type="button"
                class="connector-secondary-action"
                onclick={() => navigate(selectedConnector.manageUrl!)}
              >
                {labels.manage}
              </button>
            {/if}
            {#if selectedConnector.disconnectEndpoint}
              <button
                type="button"
                class="connector-danger-action"
                bind:this={disconnectButton}
                onclick={() => void openConfirmation()}
              >
                <Unplug aria-hidden="true" size={18} />
                {labels.disconnect}
              </button>
            {/if}
          {:else if selectedStatus.state === "reconnect_required"}
            <button
              type="button"
              class="primary-button"
              onclick={() => navigate(selectedConnector.connectUrl)}
            >
              {labels.reconnect}
            </button>
          {:else if selectedStatus.state === "available" || selectedStatus.state === "disconnected"}
            <button
              type="button"
              class="primary-button"
              onclick={() => navigate(selectedConnector.connectUrl)}
            >
              {labels.connect}
            </button>
          {/if}
        </div>
      </section>
    {/if}
  </div>
</dialog>

{#if confirmationOpen && selectedConnector}
  <dialog
    class="connector-confirmation-dialog"
    role="alertdialog"
    aria-labelledby="connector-confirmation-title"
    aria-describedby="connector-confirmation-description"
    bind:this={confirmationDialog}
    oncancel={(event) => {
      event.preventDefault();
      void closeConfirmation();
    }}
  >
    <div class="connector-confirmation-surface">
      <span class="connector-warning-icon" aria-hidden="true">
        <Unplug size={24} />
      </span>
      <h2 id="connector-confirmation-title">
        {labels.disconnectConnector.replace("{name}", selectedConnector.name)}
      </h2>
      <p id="connector-confirmation-description">
        {labels.disconnectWarning}
      </p>
      {#if confirmationError}
        <div class="connector-confirmation-error" role="alert">
          <CircleAlert aria-hidden="true" size={18} />
          <span>{confirmationError}</span>
        </div>
      {/if}
      <div class="connector-confirmation-actions">
        <button
          type="button"
          bind:this={cancelButton}
          disabled={disconnecting}
          onclick={() => void closeConfirmation()}
        >
          {labels.cancel}
        </button>
        <button
          type="button"
          class="connector-danger-action"
          disabled={disconnecting}
          onclick={() => void confirmDisconnect()}
        >
          {#if disconnecting}
            <LoaderCircle class="status-spinner" aria-hidden="true" size={18} />
            {labels.statusDisconnecting}
          {:else}
            <Unplug aria-hidden="true" size={18} />
            {labels.disconnect}
          {/if}
        </button>
      </div>
    </div>
  </dialog>
{/if}

<div class="sr-only" role="status" aria-live="polite">{announcement}</div>

<style>
  .connector-dialog,
  .connector-confirmation-dialog {
    width: min(calc(100% - 32px), 660px);
    max-height: min(88dvh, 760px);
    padding: 0;
    color: var(--text);
    background: transparent;
    border: 0;
    border-radius: var(--radius);
    box-shadow: var(--shadow);
  }

  .connector-confirmation-dialog {
    width: min(calc(100% - 32px), 480px);
  }

  .connector-dialog::backdrop,
  .connector-confirmation-dialog::backdrop {
    background: rgb(8 15 30 / 68%);
    backdrop-filter: blur(4px);
  }

  .connector-dialog-surface,
  .connector-confirmation-surface {
    overflow: auto;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
  }

  .connector-dialog-surface {
    max-height: min(88dvh, 760px);
  }

  .connector-dialog-surface > header {
    position: sticky;
    z-index: 1;
    top: 0;
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 20px;
    padding: 20px 22px 16px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
  }

  .connector-dialog-eyebrow {
    display: block;
    margin-bottom: 3px;
    color: var(--primary);
    font-size: 0.72rem;
    font-weight: 780;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  .connector-dialog h2,
  .connector-confirmation-dialog h2 {
    margin: 0;
    color: var(--text);
    line-height: 1.25;
  }

  .connector-close-button {
    display: grid;
    width: 44px;
    min-height: 44px;
    flex: 0 0 auto;
    place-items: center;
    color: var(--text-muted);
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 11px;
  }

  .connector-picker {
    display: grid;
    gap: 7px;
    padding: 18px 22px;
    color: var(--text);
    font-size: 0.88rem;
    font-weight: 750;
    background: var(--surface-muted);
    border-bottom: 1px solid var(--border);
  }

  .connector-picker select {
    width: 100%;
    text-transform: none;
  }

  .connector-details {
    display: grid;
    gap: 18px;
    padding: 22px;
  }

  .connector-identity {
    display: flex;
    gap: 14px;
    align-items: flex-start;
  }

  .connector-icon {
    display: grid;
    width: 54px;
    height: 54px;
    flex: 0 0 auto;
    place-items: center;
    color: var(--primary);
    background: color-mix(in srgb, var(--primary) 10%, var(--surface));
    border: 1px solid color-mix(in srgb, var(--primary) 28%, var(--border));
    border-radius: 15px;
  }

  .connector-identity h3 {
    margin: 1px 0 5px;
    font-size: 1.15rem;
  }

  .connector-identity p,
  .connector-privacy,
  .connector-confirmation-surface > p {
    margin: 0;
    color: var(--text-muted);
    line-height: 1.55;
  }

  .connector-status {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    gap: 10px;
    align-items: center;
    min-height: 58px;
    padding: 11px 12px;
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 12px;
  }

  .connector-status > div {
    display: grid;
    gap: 2px;
  }

  .connector-status strong {
    font-size: 0.88rem;
  }

  .connector-status span {
    color: var(--text-muted);
    font-size: 0.8rem;
  }

  .connector-status-success {
    border-color: color-mix(in srgb, var(--primary) 42%, var(--border));
  }

  .connector-status-success > :global(svg) {
    color: var(--primary);
  }

  .connector-status-error {
    color: var(--danger);
    background: var(--danger-surface);
    border-color: var(--danger);
  }

  .connector-status button,
  .connector-secondary-action,
  .connector-danger-action,
  .connector-confirmation-actions > button {
    display: inline-flex;
    min-height: 44px;
    align-items: center;
    justify-content: center;
    gap: 7px;
    padding: 9px 13px;
    color: var(--text);
    background: var(--surface);
    border: 2px solid var(--border);
    border-radius: 10px;
    font-weight: 750;
  }

  .connector-capabilities h4 {
    margin: 0 0 9px;
    font-size: 0.9rem;
  }

  .connector-capabilities ul {
    display: grid;
    gap: 8px;
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .connector-capabilities li {
    display: flex;
    gap: 9px;
    align-items: flex-start;
    padding: 10px 11px;
    background: var(--surface-muted);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  .connector-capabilities li > :global(svg) {
    flex: 0 0 auto;
    margin-top: 2px;
    color: var(--primary);
  }

  .connector-capabilities li > span {
    display: grid;
    gap: 2px;
  }

  .connector-capabilities li span span {
    color: var(--text-muted);
    font-size: 0.8rem;
  }

  .connector-capabilities small {
    width: fit-content;
    margin-top: 3px;
    padding: 3px 7px;
    color: var(--text);
    background: color-mix(in srgb, var(--primary) 10%, var(--surface));
    border-radius: 999px;
    font-weight: 720;
  }

  .connector-privacy {
    padding: 11px 12px;
    background: color-mix(in srgb, var(--primary) 7%, var(--surface));
    border-left: 3px solid var(--primary);
    border-radius: 4px 10px 10px 4px;
    font-size: 0.82rem;
  }

  .connector-actions,
  .connector-confirmation-actions {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 9px;
  }

  .connector-actions .primary-button {
    min-width: 120px;
  }

  .connector-danger-action {
    color: var(--danger) !important;
    background: var(--danger-surface) !important;
    border-color: var(--danger) !important;
  }

  .connector-confirmation-surface {
    display: grid;
    gap: 13px;
    padding: 24px;
  }

  .connector-warning-icon {
    display: grid;
    width: 48px;
    height: 48px;
    place-items: center;
    color: var(--danger);
    background: var(--danger-surface);
    border: 1px solid var(--danger);
    border-radius: 14px;
  }

  .connector-confirmation-error {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    padding: 10px 11px;
    color: var(--danger);
    background: var(--danger-surface);
    border: 1px solid var(--danger);
    border-radius: 10px;
  }

  @media (max-width: 560px) {
    .connector-dialog,
    .connector-confirmation-dialog {
      width: min(calc(100% - 16px), 660px);
      max-height: calc(100dvh - 16px);
    }

    .connector-dialog-surface {
      max-height: calc(100dvh - 16px);
    }

    .connector-dialog-surface > header,
    .connector-picker,
    .connector-details {
      padding-inline: 16px;
    }

    .connector-status {
      grid-template-columns: auto minmax(0, 1fr);
    }

    .connector-status button {
      grid-column: 1 / -1;
      width: 100%;
    }

    .connector-actions,
    .connector-confirmation-actions {
      display: grid;
      grid-template-columns: 1fr;
    }

    .connector-actions > button,
    .connector-confirmation-actions > button {
      width: 100%;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .connector-dialog,
    .connector-confirmation-dialog {
      scroll-behavior: auto;
    }
  }
</style>
