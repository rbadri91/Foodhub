"""Project-wide pytest fixtures.

Test environment defaults (SECRET_KEY, SECURE_SSL_REDIRECT) live in
pytest.ini via pytest-env, because Django settings load before conftest.
"""
import pytest


@pytest.fixture(autouse=True)
def _reset_throttles():
    """Throttle counters live in the cache; don't let them leak between tests."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()
