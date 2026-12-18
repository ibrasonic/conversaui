from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import urlparse

CONNECTOR_ICONS = frozenset(
    {
        "calendar",
        "cloud",
        "database",
        "drive",
        "link",
        "mail",
        "message",
        "notebook",
        "plug",
    }
)
_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")


@dataclass(frozen=True, slots=True)
class ConnectorCapability:
    id: str
    name: str
    description: str = ""
    requires_confirmation: bool = False

    def __post_init__(self) -> None:
        _validate_identifier(self.id, "ConnectorCapability id")
        _validate_text(self.name, "ConnectorCapability name", 100)
        _validate_optional_text(
            self.description,
            "ConnectorCapability description",
            300,
        )

    def to_dict(self) -> dict[str, str | bool]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "requiresConfirmation": self.requires_confirmation,
        }


@dataclass(frozen=True, slots=True)
class Connector:
    id: str
    name: str
    description: str
    status_endpoint: str
    connect_url: str
    icon: str = "plug"
    manage_url: str | None = None
    disconnect_endpoint: str | None = None
    capabilities: tuple[ConnectorCapability, ...] = ()
    privacy_notice: str = (
        "Connection and account data are managed by the application, not ConversaUI."
    )

    def __init__(
        self,
        id: str,
        name: str,
        description: str,
        *,
        status_endpoint: str,
        connect_url: str,
        icon: str = "plug",
        manage_url: str | None = None,
        disconnect_endpoint: str | None = None,
        capabilities: Sequence[ConnectorCapability] = (),
        privacy_notice: str = (
            "Connection and account data are managed by the application, "
            "not ConversaUI."
        ),
    ) -> None:
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "status_endpoint", status_endpoint)
        object.__setattr__(self, "connect_url", connect_url)
        object.__setattr__(self, "icon", icon)
        object.__setattr__(self, "manage_url", manage_url)
        object.__setattr__(self, "disconnect_endpoint", disconnect_endpoint)
        object.__setattr__(self, "capabilities", tuple(capabilities))
        object.__setattr__(self, "privacy_notice", privacy_notice)
        self.__post_init__()

    def __post_init__(self) -> None:
        _validate_identifier(self.id, "Connector id")
        _validate_text(self.name, "Connector name", 100)
        _validate_text(self.description, "Connector description", 500)
        _validate_url(self.status_endpoint, "Connector status_endpoint")
        _validate_url(self.connect_url, "Connector connect_url")
        if self.manage_url is not None:
            _validate_url(self.manage_url, "Connector manage_url")
        if self.disconnect_endpoint is not None:
            _validate_url(
                self.disconnect_endpoint,
                "Connector disconnect_endpoint",
            )
        if self.icon not in CONNECTOR_ICONS:
            icons = ", ".join(sorted(CONNECTOR_ICONS))
            raise ValueError(f"Connector icon must be one of: {icons}.")
        if len(self.capabilities) > 50:
            raise ValueError("Connector cannot contain more than 50 capabilities.")
        capability_ids = [capability.id for capability in self.capabilities]
        if len(capability_ids) != len(set(capability_ids)):
            raise ValueError("Connector capability ids must be unique.")
        _validate_text(self.privacy_notice, "Connector privacy_notice", 500)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "icon": self.icon,
            "statusEndpoint": self.status_endpoint,
            "connectUrl": self.connect_url,
            "manageUrl": self.manage_url,
            "disconnectEndpoint": self.disconnect_endpoint,
            "capabilities": [
                capability.to_dict() for capability in self.capabilities
            ],
            "privacyNotice": self.privacy_notice,
        }


@dataclass(frozen=True, slots=True)
class Connectors:
    providers: tuple[Connector, ...]

    def __init__(self, providers: Sequence[Connector]) -> None:
        object.__setattr__(self, "providers", tuple(providers))
        self.__post_init__()

    def __post_init__(self) -> None:
        if not self.providers:
            raise ValueError("Connectors requires at least one provider.")
        provider_ids = [provider.id for provider in self.providers]
        if len(provider_ids) != len(set(provider_ids)):
            raise ValueError("Connector ids must be unique.")

    def to_dict(self) -> dict[str, object]:
        return {
            "enabled": True,
            "providers": [provider.to_dict() for provider in self.providers],
        }


def _validate_identifier(value: str, name: str) -> None:
    if not _IDENTIFIER.fullmatch(value):
        raise ValueError(
            f"{name} must start with a lowercase letter and contain only lowercase "
            "letters, numbers, underscores, or hyphens, with at most 64 characters."
        )


def _validate_text(value: str, name: str, max_length: int) -> None:
    if not value.strip():
        raise ValueError(f"{name} cannot be empty.")
    if len(value) > max_length:
        raise ValueError(f"{name} cannot exceed {max_length} characters.")
    if any(ord(character) < 32 for character in value):
        raise ValueError(f"{name} cannot contain control characters.")


def _validate_optional_text(value: str, name: str, max_length: int) -> None:
    if value:
        _validate_text(value, name, max_length)


def _validate_url(value: str, name: str) -> None:
    if not value.strip():
        raise ValueError(f"{name} cannot be empty.")
    parsed = urlparse(value)
    if parsed.fragment:
        raise ValueError(f"{name} cannot contain a URL fragment.")
    if parsed.username or parsed.password:
        raise ValueError(f"{name} cannot contain URL credentials.")
    if parsed.scheme:
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"{name} must use HTTP or HTTPS.")
        return
    if not value.startswith("/") or value.startswith("//"):
        raise ValueError(
            f"{name} must be an absolute HTTP(S) URL or a root-relative path."
        )
