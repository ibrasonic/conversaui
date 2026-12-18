<script lang="ts">
  import {
    CheckCircle2,
    LoaderCircle,
    Send,
    TriangleAlert,
  } from "@lucide/svelte";
  import { tick } from "svelte";

  import type {
    ChatFormData,
    FormFieldData,
    FormSubmitResult,
    FormValue,
  } from "./types";

  let {
    form,
    disabled = false,
    onsubmit,
  }: {
    form: ChatFormData;
    disabled?: boolean;
    onsubmit: (values: Record<string, FormValue>) => Promise<FormSubmitResult>;
  } = $props();

  let errors = $state<Record<string, string>>({});
  let submitting = $state(false);
  let submitted = $state(false);
  let submissionFailed = $state(false);
  let resultStatus = $state<HTMLElement>();

  function describedBy(field: FormFieldData): string | undefined {
    const ids = [
      field.description ? `${form.id}-${field.name}-help` : "",
      errors[field.name] ? `${form.id}-${field.name}-error` : "",
    ].filter(Boolean);
    return ids.length ? ids.join(" ") : undefined;
  }

  function valuesFrom(formElement: HTMLFormElement): Record<string, FormValue> {
    const data = new FormData(formElement);
    const values: Record<string, FormValue> = {};
    for (const field of form.fields) {
      if (field.type === "checkbox") {
        values[field.name] = data.has(field.name);
      } else if (field.type === "checkbox_group") {
        values[field.name] = data.getAll(field.name).map(String);
      } else if (field.type === "number") {
        const raw = String(data.get(field.name) ?? "");
        values[field.name] = raw === "" ? "" : Number(raw);
      } else {
        values[field.name] = String(data.get(field.name) ?? "");
      }
    }
    return values;
  }

  function validate(values: Record<string, FormValue>): Record<string, string> {
    const nextErrors: Record<string, string> = {};
    for (const field of form.fields) {
      const value = values[field.name];
      if (field.type === "checkbox") {
        if (field.required && value !== true) {
          nextErrors[field.name] = "This confirmation is required.";
        }
        continue;
      }
      if (field.type === "checkbox_group") {
        if (field.required && (!Array.isArray(value) || value.length === 0)) {
          nextErrors[field.name] = "Choose at least one option.";
        }
        continue;
      }
      if (field.type === "number") {
        if (field.required && value === "") {
          nextErrors[field.name] = "This field is required.";
        } else if (typeof value === "number") {
          if (!Number.isFinite(value)) {
            nextErrors[field.name] = "Enter a valid number.";
          } else if (field.minValue !== null && value < field.minValue) {
            nextErrors[field.name] =
              `Enter a value of at least ${field.minValue}.`;
          } else if (field.maxValue !== null && value > field.maxValue) {
            nextErrors[field.name] =
              `Enter a value no greater than ${field.maxValue}.`;
          }
        }
        continue;
      }

      const text = typeof value === "string" ? value.trim() : "";
      if (field.required && !text) {
        nextErrors[field.name] =
          field.type === "combobox" ||
          field.type === "select" ||
          field.type === "radio"
            ? "Choose an option."
            : "This field is required.";
      } else if (
        text &&
        field.minLength !== null &&
        [...text].length < field.minLength
      ) {
        nextErrors[field.name] =
          `Enter at least ${field.minLength} characters.`;
      } else if (
        text &&
        field.maxLength !== null &&
        [...text].length > field.maxLength
      ) {
        nextErrors[field.name] =
          `Enter no more than ${field.maxLength} characters.`;
      } else if (
        field.type === "email" &&
        text &&
        !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(text)
      ) {
        nextErrors[field.name] = "Enter a valid email address.";
      } else if (
        field.type === "date" &&
        text &&
        field.minDate &&
        text < field.minDate
      ) {
        nextErrors[field.name] = `Choose a date on or after ${field.minDate}.`;
      } else if (
        field.type === "date" &&
        text &&
        field.maxDate &&
        text > field.maxDate
      ) {
        nextErrors[field.name] = `Choose a date on or before ${field.maxDate}.`;
      }
    }
    return nextErrors;
  }

  async function focusFirstError(formElement: HTMLFormElement): Promise<void> {
    await tick();
    const firstName = form.fields.find((field) => errors[field.name])?.name;
    if (!firstName) return;
    formElement
      .querySelector<HTMLElement>(`[name="${CSS.escape(firstName)}"]`)
      ?.focus();
  }

  async function submit(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    if (submitting || submitted || disabled) return;

    const formElement = event.currentTarget as HTMLFormElement;
    const values = valuesFrom(formElement);
    errors = validate(values);
    if (Object.keys(errors).length) {
      await focusFirstError(formElement);
      return;
    }

    submitting = true;
    const result = await onsubmit(values);
    submitting = false;
    if (result.success || result.submitted) {
      submitted = true;
      submissionFailed = !result.success;
      errors = {};
      formElement.reset();
      await tick();
      resultStatus?.focus();
      return;
    }
    errors = result.fieldErrors ?? {};
    await focusFirstError(formElement);
  }
</script>

{#if submitted}
  <div
    class:chat-form-submission-error={submissionFailed}
    class="chat-form-success"
    role={submissionFailed ? "alert" : "status"}
    tabindex="-1"
    bind:this={resultStatus}
  >
    {#if submissionFailed}
      <TriangleAlert aria-hidden="true" size={20} strokeWidth={2.2} />
    {:else}
      <CheckCircle2 aria-hidden="true" size={20} strokeWidth={2.2} />
    {/if}
    <div>
      {#if submissionFailed}
        <strong>The form was received, but processing did not complete.</strong>
        <span>
          Do not submit it again. Contact the application owner for help.
        </span>
      {:else}
        <strong>{form.successMessage}</strong>
        <span>
          Your submitted values were not added to the AI conversation.
        </span>
      {/if}
    </div>
  </div>
{:else}
  <form class="chat-form" aria-label={form.title} onsubmit={submit} novalidate>
    <fieldset disabled={disabled || submitting}>
      <legend>{form.title}</legend>
      {#if form.description}
        <p class="chat-form-description">{form.description}</p>
      {/if}

      <div class="chat-form-fields">
        {#each form.fields as field (field.name)}
          <div
            class:chat-form-field-error={Boolean(errors[field.name])}
            class="chat-form-field"
          >
            {#if field.type === "radio" || field.type === "checkbox_group"}
              <fieldset
                class="chat-form-choice-group"
                aria-describedby={describedBy(field)}
              >
                <legend>
                  {field.label}
                  {#if field.required}<span aria-hidden="true">*</span>{/if}
                </legend>
                {#if field.description}
                  <p id={`${form.id}-${field.name}-help`}>
                    {field.description}
                  </p>
                {/if}
                <div class="chat-form-options">
                  {#each field.options as option}
                    <label>
                      <input
                        type={field.type === "radio" ? "radio" : "checkbox"}
                        name={field.name}
                        value={option.value}
                        aria-invalid={errors[field.name] ? "true" : undefined}
                      />
                      <span>{option.label}</span>
                    </label>
                  {/each}
                </div>
              </fieldset>
            {:else if field.type === "checkbox"}
              <label class="chat-form-checkbox">
                <input
                  type="checkbox"
                  name={field.name}
                  aria-describedby={describedBy(field)}
                  aria-invalid={errors[field.name] ? "true" : undefined}
                />
                <span>
                  {field.label}
                  {#if field.required}<span aria-hidden="true">*</span>{/if}
                </span>
              </label>
              {#if field.description}
                <p id={`${form.id}-${field.name}-help`}>
                  {field.description}
                </p>
              {/if}
            {:else}
              <label for={`${form.id}-${field.name}`}>
                {field.label}
                {#if field.required}<span aria-hidden="true">*</span>{/if}
              </label>
              {#if field.description}
                <p id={`${form.id}-${field.name}-help`}>
                  {field.description}
                </p>
              {/if}
              {#if field.type === "textarea"}
                <textarea
                  id={`${form.id}-${field.name}`}
                  name={field.name}
                  rows="4"
                  placeholder={field.placeholder}
                  minlength={field.minLength ?? undefined}
                  maxlength={field.maxLength ?? undefined}
                  aria-describedby={describedBy(field)}
                  aria-invalid={errors[field.name] ? "true" : undefined}
                ></textarea>
              {:else if field.type === "combobox" || field.type === "select"}
                <select
                  id={`${form.id}-${field.name}`}
                  name={field.name}
                  aria-describedby={describedBy(field)}
                  aria-invalid={errors[field.name] ? "true" : undefined}
                >
                  <option value="">Choose an option</option>
                  {#each field.options as option}
                    <option value={option.value}>{option.label}</option>
                  {/each}
                </select>
              {:else}
                <input
                  id={`${form.id}-${field.name}`}
                  name={field.name}
                  type={field.type}
                  placeholder={field.placeholder}
                  minlength={field.minLength ?? undefined}
                  maxlength={field.maxLength ?? undefined}
                  min={field.type === "number"
                    ? (field.minValue ?? undefined)
                    : (field.minDate ?? undefined)}
                  max={field.type === "number"
                    ? (field.maxValue ?? undefined)
                    : (field.maxDate ?? undefined)}
                  aria-describedby={describedBy(field)}
                  aria-invalid={errors[field.name] ? "true" : undefined}
                />
              {/if}
            {/if}
            {#if errors[field.name]}
              <p class="chat-form-error" id={`${form.id}-${field.name}-error`}>
                <TriangleAlert aria-hidden="true" size={15} />
                {errors[field.name]}
              </p>
            {/if}
          </div>
        {/each}
      </div>

      <p class="chat-form-required">
        <span aria-hidden="true">*</span> Required fields
      </p>
      <button class="primary-button chat-form-submit" type="submit">
        {#if submitting}
          <LoaderCircle class="status-spinner" aria-hidden="true" size={18} />
          Submitting
        {:else}
          <Send aria-hidden="true" size={18} />
          {form.submitLabel}
        {/if}
      </button>
    </fieldset>
  </form>
{/if}
