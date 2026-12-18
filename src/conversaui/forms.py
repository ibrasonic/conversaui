from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date
from types import MappingProxyType
from typing import Any, Literal, Protocol, TypeAlias

FieldType: TypeAlias = Literal[
    "text",
    "textarea",
    "email",
    "tel",
    "number",
    "combobox",
    "select",
    "radio",
    "checkbox",
    "checkbox_group",
    "date",
]
FormValue: TypeAlias = str | float | bool | tuple[str, ...]

_FIELD_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_TEXT_TYPES = {"text", "textarea", "email", "tel"}
_OPTION_TYPES = {"combobox", "select", "radio", "checkbox_group"}
_SUPPORTED_TYPES = _TEXT_TYPES | _OPTION_TYPES | {"number", "checkbox", "date"}


@dataclass(frozen=True, slots=True)
class FormOption:
    value: str
    label: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("FormOption value cannot be empty.")
        if not self.label.strip():
            raise ValueError("FormOption label cannot be empty.")


@dataclass(frozen=True, slots=True)
class FormField:
    name: str
    label: str
    type: FieldType = "text"
    required: bool = False
    description: str = ""
    placeholder: str = ""
    options: tuple[FormOption, ...] = ()
    min_length: int | None = None
    max_length: int | None = None
    min_value: float | None = None
    max_value: float | None = None
    min_date: str | None = None
    max_date: str | None = None

    def __init__(
        self,
        name: str,
        label: str,
        *,
        type: FieldType = "text",
        required: bool = False,
        description: str = "",
        placeholder: str = "",
        options: Sequence[FormOption] = (),
        min_length: int | None = None,
        max_length: int | None = None,
        min_value: float | None = None,
        max_value: float | None = None,
        min_date: str | None = None,
        max_date: str | None = None,
    ) -> None:
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "label", label)
        object.__setattr__(self, "type", type)
        object.__setattr__(self, "required", required)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "placeholder", placeholder)
        object.__setattr__(self, "options", tuple(options))
        object.__setattr__(self, "min_length", min_length)
        object.__setattr__(self, "max_length", max_length)
        object.__setattr__(self, "min_value", min_value)
        object.__setattr__(self, "max_value", max_value)
        object.__setattr__(self, "min_date", min_date)
        object.__setattr__(self, "max_date", max_date)
        self.__post_init__()

    def __post_init__(self) -> None:
        if not _FIELD_NAME.fullmatch(self.name):
            raise ValueError(
                "FormField name must start with a letter and contain only letters, "
                "numbers, or underscores, with at most 64 characters."
            )
        if not self.label.strip():
            raise ValueError("FormField label cannot be empty.")
        if self.type not in _SUPPORTED_TYPES:
            raise ValueError(f"Unsupported form field type: {self.type}.")
        if self.type in _OPTION_TYPES:
            if not self.options:
                raise ValueError(f"FormField type {self.type!r} requires options.")
            values = [option.value for option in self.options]
            if len(values) != len(set(values)):
                raise ValueError("FormField option values must be unique.")
        elif self.options:
            raise ValueError(
                f"FormField type {self.type!r} does not accept options."
            )
        if self.min_length is not None and self.min_length < 0:
            raise ValueError("FormField min_length cannot be negative.")
        if self.max_length is not None and self.max_length <= 0:
            raise ValueError("FormField max_length must be greater than zero.")
        if (
            self.min_length is not None
            and self.max_length is not None
            and self.min_length > self.max_length
        ):
            raise ValueError("FormField min_length cannot exceed max_length.")
        if (self.min_length is not None or self.max_length is not None) and (
            self.type not in _TEXT_TYPES
        ):
            raise ValueError(
                "FormField min_length and max_length apply only to text fields."
            )
        if (self.min_value is not None or self.max_value is not None) and (
            self.type != "number"
        ):
            raise ValueError(
                "FormField min_value and max_value apply only to number fields."
            )
        if (
            self.min_value is not None
            and self.max_value is not None
            and self.min_value > self.max_value
        ):
            raise ValueError("FormField min_value cannot exceed max_value.")
        if (self.min_date is not None or self.max_date is not None) and (
            self.type != "date"
        ):
            raise ValueError(
                "FormField min_date and max_date apply only to date fields."
            )
        parsed_min = _parse_configured_date(self.min_date, "min_date")
        parsed_max = _parse_configured_date(self.max_date, "max_date")
        if parsed_min and parsed_max and parsed_min > parsed_max:
            raise ValueError("FormField min_date cannot exceed max_date.")

    @property
    def effective_max_length(self) -> int | None:
        if self.type not in _TEXT_TYPES:
            return None
        if self.max_length is not None:
            return self.max_length
        if self.type == "textarea":
            return 2_000
        if self.type == "email":
            return 320
        return 200

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": self.name,
            "label": self.label,
            "type": self.type,
            "required": self.required,
            "description": self.description,
            "placeholder": self.placeholder,
            "options": [asdict(option) for option in self.options],
            "minLength": self.min_length,
            "maxLength": self.effective_max_length,
            "minValue": self.min_value,
            "maxValue": self.max_value,
            "minDate": self.min_date,
            "maxDate": self.max_date,
        }
        return payload


@dataclass(frozen=True, slots=True)
class FormSubmission:
    form_name: str
    values: Mapping[str, FormValue]

    def __init__(self, form_name: str, values: Mapping[str, FormValue]) -> None:
        object.__setattr__(self, "form_name", form_name)
        object.__setattr__(self, "values", MappingProxyType(dict(values)))


class FormHandler(Protocol):
    def __call__(self, submission: FormSubmission) -> Any: ...


@dataclass(frozen=True, slots=True)
class ChatForm:
    name: str
    title: str
    fields: tuple[FormField, ...]
    handler: FormHandler
    description: str = ""
    submit_label: str = "Submit"
    success_message: str = "Submitted successfully."

    def __init__(
        self,
        name: str,
        title: str,
        fields: Sequence[FormField],
        handler: FormHandler,
        *,
        description: str = "",
        submit_label: str = "Submit",
        success_message: str = "Submitted successfully.",
    ) -> None:
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "fields", tuple(fields))
        object.__setattr__(self, "handler", handler)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "submit_label", submit_label)
        object.__setattr__(self, "success_message", success_message)
        self.__post_init__()

    def __post_init__(self) -> None:
        if not _FIELD_NAME.fullmatch(self.name):
            raise ValueError(
                "ChatForm name must start with a letter and contain only letters, "
                "numbers, or underscores, with at most 64 characters."
            )
        if not self.title.strip():
            raise ValueError("ChatForm title cannot be empty.")
        if not self.fields:
            raise ValueError("ChatForm requires at least one field.")
        if len(self.fields) > 50:
            raise ValueError("ChatForm cannot contain more than 50 fields.")
        names = [field.name for field in self.fields]
        if len(names) != len(set(names)):
            raise ValueError("ChatForm field names must be unique.")
        if not callable(self.handler):
            raise TypeError("ChatForm handler must be callable.")
        if not self.submit_label.strip():
            raise ValueError("ChatForm submit_label cannot be empty.")
        if not self.success_message.strip():
            raise ValueError("ChatForm success_message cannot be empty.")

    def to_dict(self, instance_id: str) -> dict[str, Any]:
        return {
            "id": instance_id,
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "submitLabel": self.submit_label,
            "successMessage": self.success_message,
            "fields": [field.to_dict() for field in self.fields],
        }


@dataclass(frozen=True, slots=True)
class FormSettings:
    max_active_forms: int = 100
    expires_after_seconds: int = 30 * 60
    max_submission_bytes: int = 64 * 1024

    def __post_init__(self) -> None:
        if self.max_active_forms <= 0:
            raise ValueError("FormSettings max_active_forms must be greater than zero.")
        if self.expires_after_seconds <= 0:
            raise ValueError(
                "FormSettings expires_after_seconds must be greater than zero."
            )
        if self.max_submission_bytes <= 0:
            raise ValueError(
                "FormSettings max_submission_bytes must be greater than zero."
            )


def validate_form_values(
    form: ChatForm,
    raw_values: object,
) -> tuple[dict[str, FormValue], dict[str, str]]:
    if not isinstance(raw_values, dict):
        raise ValueError("`values` must be a JSON object.")

    fields_by_name = {field.name: field for field in form.fields}
    unknown = sorted(set(raw_values) - set(fields_by_name))
    if unknown:
        raise ValueError(f"Unknown form fields: {', '.join(unknown)}.")

    values: dict[str, FormValue] = {}
    errors: dict[str, str] = {}
    for field in form.fields:
        raw_value = raw_values.get(field.name)
        value, error = _validate_field(field, raw_value)
        if error:
            errors[field.name] = error
        elif value is not None:
            values[field.name] = value
    return values, errors


def _validate_field(
    field: FormField,
    raw_value: object,
) -> tuple[FormValue | None, str | None]:
    if field.type in _TEXT_TYPES:
        if raw_value is None:
            raw_value = ""
        if not isinstance(raw_value, str):
            return None, "Enter a valid text value."
        value = raw_value.strip()
        if field.required and not value:
            return None, "This field is required."
        if not value:
            return None, None
        if field.min_length is not None and len(value) < field.min_length:
            return None, f"Enter at least {field.min_length} characters."
        max_length = field.effective_max_length
        if max_length is not None and len(value) > max_length:
            return None, f"Enter no more than {max_length} characters."
        if field.type == "email" and not _EMAIL.fullmatch(value):
            return None, "Enter a valid email address."
        return value, None

    if field.type == "number":
        if raw_value in (None, ""):
            if field.required:
                return None, "This field is required."
            return None, None
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
            return None, "Enter a valid number."
        number_value = float(raw_value)
        if not math.isfinite(number_value):
            return None, "Enter a finite number."
        if field.min_value is not None and number_value < field.min_value:
            return None, f"Enter a value of at least {field.min_value:g}."
        if field.max_value is not None and number_value > field.max_value:
            return None, f"Enter a value no greater than {field.max_value:g}."
        return number_value, None

    if field.type == "date":
        if raw_value in (None, ""):
            if field.required:
                return None, "This field is required."
            return None, None
        if not isinstance(raw_value, str):
            return None, "Enter a valid date."
        try:
            date_value = date.fromisoformat(raw_value)
        except ValueError:
            return None, "Enter a valid date."
        min_date = _parse_configured_date(field.min_date, "min_date")
        max_date = _parse_configured_date(field.max_date, "max_date")
        if min_date and date_value < min_date:
            return None, f"Choose a date on or after {field.min_date}."
        if max_date and date_value > max_date:
            return None, f"Choose a date on or before {field.max_date}."
        return raw_value, None

    if field.type in {"combobox", "select", "radio"}:
        if raw_value in (None, ""):
            if field.required:
                return None, "Choose an option."
            return None, None
        if not isinstance(raw_value, str):
            return None, "Choose a valid option."
        allowed = {option.value for option in field.options}
        if raw_value not in allowed:
            return None, "Choose a valid option."
        return raw_value, None

    if field.type == "checkbox":
        if not isinstance(raw_value, bool):
            return None, "Choose whether this option applies."
        if field.required and not raw_value:
            return None, "This confirmation is required."
        return raw_value, None

    if field.type == "checkbox_group":
        if raw_value is None:
            raw_value = []
        if not isinstance(raw_value, list) or not all(
            isinstance(item, str) for item in raw_value
        ):
            return None, "Choose valid options."
        if len(raw_value) != len(set(raw_value)):
            return None, "Each option can be chosen only once."
        allowed = {option.value for option in field.options}
        if any(item not in allowed for item in raw_value):
            return None, "Choose valid options."
        if field.required and not raw_value:
            return None, "Choose at least one option."
        return tuple(raw_value), None

    raise AssertionError(f"Unsupported form field type: {field.type}")


def _parse_configured_date(value: str | None, name: str) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"FormField {name} must use YYYY-MM-DD format.") from error
