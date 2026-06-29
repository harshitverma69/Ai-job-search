"""E2E tests — require running Docker stack."""

import pytest

pytestmark = pytest.mark.skip(reason="E2E scaffold — run against docker compose stack")


def test_placeholder():
    assert True
