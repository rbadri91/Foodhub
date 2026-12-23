"""Security guarantees for auth and deployment settings.

Rate limits slow password guessing and cap spend on the paid chat
endpoint; production settings refuse to boot without a real SECRET_KEY
and turn on HTTPS hardening.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from rest_framework.test import APIClient

from accounts.models import User

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def user(db):
    return User.objects.create_user("badri", email="b@example.com", password="test-pass-123")


def test_login_is_rate_limited(user):
    client = APIClient()
    bad = {"username": "badri", "password": "wrong"}
    for _ in range(10):
        assert client.post("/api/auth/token/", bad, format="json").status_code == 401
    # 11th attempt in the same minute is throttled, even with the right password.
    good = {"username": "badri", "password": "test-pass-123"}
    assert client.post("/api/auth/token/", good, format="json").status_code == 429


def test_login_still_works_under_limit(user):
    res = APIClient().post(
        "/api/auth/token/", {"username": "badri", "password": "test-pass-123"}, format="json"
    )
    assert res.status_code == 200
    assert "access" in res.data


def test_register_is_rate_limited(db):
    client = APIClient()
    for _ in range(10):
        client.post("/api/auth/register/", {}, format="json")
    assert client.post("/api/auth/register/", {}, format="json").status_code == 429


def test_chat_is_rate_limited(db, settings):
    settings.ANTHROPIC_API_KEY = ""  # 503 path: no real API call
    client = APIClient()
    for _ in range(20):
        assert client.post("/api/chat/", {"message": "hi"}, format="json").status_code == 503
    assert client.post("/api/chat/", {"message": "hi"}, format="json").status_code == 429


def _load_settings(**env):
    """Import foodhub.settings in a clean interpreter, ignoring backend/.env."""
    code = (
        "import environ; environ.Env.read_env = staticmethod(lambda *a, **k: None)\n"
        "from foodhub import settings as s\n"
        "print(s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE,"
        " s.SECURE_HSTS_SECONDS)\n"
    )
    clean = {k: v for k, v in os.environ.items() if k not in {"SECRET_KEY", "DEBUG", "SECURE_SSL_REDIRECT"}}
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND_DIR,
        env={**clean, **env},
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_requires_secret_key():
    result = _load_settings(DEBUG="False")
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr
    assert "SECRET_KEY" in result.stderr


def test_production_enables_https_hardening():
    result = _load_settings(DEBUG="False", SECRET_KEY="x" * 50)
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["True", "True", "True", "3600"]
