"""POST /publish requires a bearer token (FAL-48)."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from falcon_messenger.config import Settings
from falcon_messenger.publishers.base import PublishResult
from falcon_messenger.server import create_app

from .conftest import TEST_TOKEN

MSG = {"message": "hello"}


def _post(settings, headers=None):
    with patch(
        "falcon_messenger.publishers.discord.DiscordPublisher.publish",
        new=AsyncMock(return_value=PublishResult(success=True, message_id="1")),
    ) as sent, TestClient(create_app(settings)) as c:
        return c.post("/publish", json=MSG, headers=headers or {}), sent


@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer wrong"},
    {"Authorization": TEST_TOKEN},  # no scheme
    {"Authorization": f"Basic {TEST_TOKEN}"},
])
def test_publish_without_the_token_is_refused(settings_discord_only, headers):
    settings_discord_only.publish_token = TEST_TOKEN
    resp, sent = _post(settings_discord_only, headers)
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "Bearer"
    sent.assert_not_called()


def test_publish_with_the_token_is_sent(settings_discord_only):
    settings_discord_only.publish_token = TEST_TOKEN
    resp, sent = _post(settings_discord_only, {"Authorization": f"Bearer {TEST_TOKEN}"})
    assert resp.status_code == 200
    sent.assert_called_once()


def test_no_token_configured_fails_closed(settings_discord_only):
    resp, sent = _post(settings_discord_only, {"Authorization": "Bearer anything"})
    assert resp.status_code == 503
    assert "FALCON_MESSENGER_TOKEN" in resp.json()["detail"]
    sent.assert_not_called()


def test_explicit_opt_out_allows_unauthenticated(settings_discord_only):
    settings_discord_only.allow_unauthenticated_publish = True
    resp, sent = _post(settings_discord_only)
    assert resp.status_code == 200


def test_health_and_docs_stay_public(settings_discord_only):
    settings_discord_only.publish_token = TEST_TOKEN
    with TestClient(create_app(settings_discord_only)) as c:
        assert c.get("/docs").status_code == 200
        assert c.get("/config").status_code == 200


def test_token_is_read_stripped_from_env(monkeypatch):
    monkeypatch.setenv("FALCON_MESSENGER_TOKEN", "abc\n")
    monkeypatch.delenv("FALCON_MESSENGER_ALLOW_UNAUTHENTICATED", raising=False)
    s = Settings.from_env()
    assert s.publish_token == "abc"
    assert s.allow_unauthenticated_publish is False
