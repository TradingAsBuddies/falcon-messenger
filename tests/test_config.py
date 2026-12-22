"""Tests for loading settings from the environment."""

from falcon_messenger.config import Settings

WEBHOOK = "https://discord.com/api/webhooks/123/abc"


def test_webhook_url_trailing_newline_is_stripped(monkeypatch, tmp_path):
    """A secret created with echo carries a newline; it must not reach httpx (FAL-46)."""
    monkeypatch.setenv("FALCON_DISCORD_WEBHOOK_URL", WEBHOOK + "\n")
    settings = Settings.from_env(env_file=str(tmp_path / "none.env"))
    assert settings.discord.webhook_url == WEBHOOK


def test_blank_credentials_count_as_unset(monkeypatch, tmp_path):
    monkeypatch.setenv("FALCON_DISCORD_WEBHOOK_URL", "  \n")
    monkeypatch.setenv("FALCON_BLUESKY_HANDLE", " ")
    monkeypatch.setenv("FALCON_BLUESKY_APP_PASSWORD", "secret\n")
    settings = Settings.from_env(env_file=str(tmp_path / "none.env"))
    assert settings.discord.webhook_url is None
    assert not settings.discord.is_configured
    assert settings.bluesky.handle is None
    assert settings.bluesky.app_password == "secret"
