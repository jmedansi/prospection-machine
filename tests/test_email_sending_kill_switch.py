import runpy
from pathlib import Path
from unittest.mock import patch

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_brevo_sender_is_blocked_by_default(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_EMAILS", "0")
    monkeypatch.setenv("BREVO_API_KEY", "not-a-real-api-key")

    from envoi import brevo_sender

    with patch.object(brevo_sender.requests, "post") as post:
        result = brevo_sender.send_prospecting_email(
            "recipient@example.test", "Test", "Subject", "Body"
        )

    assert result["statut"] == "envoi_bloque"
    post.assert_not_called()


def test_smtp_and_resend_senders_are_blocked_by_default(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_EMAILS", "0")

    from envoi import resend_sender, smtp_sender

    with patch.object(smtp_sender.smtplib, "SMTP_SSL") as smtp, patch.object(
        resend_sender.requests, "post"
    ) as post:
        smtp_result = smtp_sender.send_prospecting_email_smtp(
            "recipient@example.test", "Test", "Subject", "Body"
        )
        resend_result = resend_sender.send_prospecting_email(
            "recipient@example.test", "Test", "Subject", "Body"
        )

    assert smtp_result["statut"] == "envoi_bloque"
    assert resend_result["statut"] == "envoi_bloque"
    smtp.assert_not_called()
    post.assert_not_called()


def test_retry_sender_is_blocked_by_default(monkeypatch, tmp_path):
    monkeypatch.setenv("ALLOW_LIVE_EMAILS", "0")

    from envoi.resend_sender_with_retry import ResendSenderWithRetry

    sender = ResendSenderWithRetry("not-a-real-api-key", str(tmp_path / "test.db"))
    with patch("requests.post") as post:
        assert sender._send_via_api("sender@example.test", "recipient@example.test", "S", "B") == (
            False,
            {"error": "envoi_bloque"},
        )
        assert sender.send_with_retry(1, "recipient@example.test", "S", "B") == (
            False,
            "envoi_bloque",
        )

    post.assert_not_called()


@pytest.mark.parametrize("script", ["diag_brevo.py", "diag_resend.py"])
def test_diagnostic_senders_are_blocked_by_default(monkeypatch, script):
    monkeypatch.setenv("ALLOW_LIVE_EMAILS", "0")
    monkeypatch.setenv("BREVO_API_KEY", "not-a-real-api-key")
    monkeypatch.setenv("RESEND_API_KEY", "not-a-real-api-key")

    with patch("requests.post") as post, pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / "envoi" / script))

    assert exc.value.code == 0
    post.assert_not_called()


def test_quota_alert_sender_is_blocked_by_default(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_EMAILS", "0")

    import config_manager

    with patch.object(config_manager, "get_config") as get_config, patch.object(
        config_manager.requests, "post"
    ) as post:
        config_manager._send_alert_email("test")

    get_config.assert_not_called()
    post.assert_not_called()
