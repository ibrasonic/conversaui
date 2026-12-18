import pytest
from starlette.testclient import TestClient

from conversaui import (
    CONNECTOR_ICONS,
    Chat,
    Connector,
    ConnectorCapability,
    Connectors,
)


def reply(message, history):
    del history
    return message


def test_connector_configuration_is_opt_in_and_serialized() -> None:
    assert TestClient(Chat(reply).app).get("/api/config").json()["connectors"] == {
        "enabled": False,
        "providers": [],
    }

    gmail = Connector(
        "gmail",
        "Gmail",
        "Search email and create drafts.",
        icon="mail",
        status_endpoint="/connectors/gmail/status",
        connect_url="/connectors/gmail/connect",
        manage_url="/connectors/gmail/manage",
        disconnect_endpoint="/connectors/gmail/disconnect",
        capabilities=[
            ConnectorCapability("search_email", "Search email"),
            ConnectorCapability(
                "send_email",
                "Send email",
                description="Send a prepared message.",
                requires_confirmation=True,
            ),
        ],
        privacy_notice="Your application controls Gmail authorization.",
    )
    config = TestClient(
        Chat(reply, connectors=Connectors([gmail])).app
    ).get("/api/config").json()["connectors"]

    assert config == {
        "enabled": True,
        "providers": [
            {
                "id": "gmail",
                "name": "Gmail",
                "description": "Search email and create drafts.",
                "icon": "mail",
                "statusEndpoint": "/connectors/gmail/status",
                "connectUrl": "/connectors/gmail/connect",
                "manageUrl": "/connectors/gmail/manage",
                "disconnectEndpoint": "/connectors/gmail/disconnect",
                "capabilities": [
                    {
                        "id": "search_email",
                        "name": "Search email",
                        "description": "",
                        "requiresConfirmation": False,
                    },
                    {
                        "id": "send_email",
                        "name": "Send email",
                        "description": "Send a prepared message.",
                        "requiresConfirmation": True,
                    },
                ],
                "privacyNotice": "Your application controls Gmail authorization.",
            }
        ],
    }


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "//evil.example/connect",
        "connectors/gmail",
        "ftp://example.com/connect",
        "https://user:password@example.com/connect",
        "https://example.com/connect#token",
    ],
)
def test_connector_rejects_unsafe_urls(url: str) -> None:
    with pytest.raises(ValueError):
        Connector(
            "gmail",
            "Gmail",
            "Email connector.",
            status_endpoint="/connectors/gmail/status",
            connect_url=url,
        )


def test_connector_rejects_unknown_icon() -> None:
    with pytest.raises(ValueError, match="icon must be one of"):
        Connector(
            "gmail",
            "Gmail",
            "Email connector.",
            icon="https://example.com/icon.svg",
            status_endpoint="/connectors/gmail/status",
            connect_url="/connectors/gmail/connect",
        )

    assert {"mail", "calendar", "drive", "message", "plug"} <= CONNECTOR_ICONS


def test_connector_and_capability_ids_are_unique() -> None:
    capability = ConnectorCapability("search", "Search")
    with pytest.raises(ValueError, match="capability ids must be unique"):
        Connector(
            "gmail",
            "Gmail",
            "Email connector.",
            status_endpoint="/connectors/gmail/status",
            connect_url="/connectors/gmail/connect",
            capabilities=[capability, capability],
        )

    gmail = Connector(
        "gmail",
        "Gmail",
        "Email connector.",
        status_endpoint="/connectors/gmail/status",
        connect_url="/connectors/gmail/connect",
    )
    with pytest.raises(ValueError, match="Connector ids must be unique"):
        Connectors([gmail, gmail])


def test_connector_identifiers_and_text_are_bounded() -> None:
    with pytest.raises(ValueError, match="lowercase letter"):
        ConnectorCapability("Send Email", "Send email")
    with pytest.raises(ValueError, match="cannot exceed 100 characters"):
        ConnectorCapability("search", "x" * 101)
    with pytest.raises(ValueError, match="requires at least one provider"):
        Connectors([])
