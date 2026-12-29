"""Shared fixtures."""

from __future__ import annotations

import pathlib
import sys
from collections.abc import AsyncGenerator, Generator
from unittest.mock import patch

import pytest

from .fake_shi import FakeSHI

# Template tests import the tools by module name (tools/<name>.py).
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "tools"))

pytest_plugins = "pytest_homeassistant_custom_component"


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "slow: expensive test (over about 5 s, or needs a network or service); "
        "see docs/design/0009-test-scoping.md",
    )


@pytest.fixture(autouse=True, scope="session")
def mock_bluetooth_adapters() -> Generator[None]:
    """Same as the plugin fixture, but tolerates a habluetooth without ``util.recover_adapter``.

    The newest plugin patches that name; a newer habluetooth no longer has it, which errors every test.
    """
    with (
        patch("habluetooth.util.recover_adapter", create=True),
        patch("bluetooth_auto_recovery.recover_adapter", create=True),
        patch("bluetooth_adapters.systems.platform.system", return_value="Linux"),
        patch("bluetooth_adapters.systems.linux.LinuxAdapters.refresh"),
        patch(
            "bluetooth_adapters.systems.linux.LinuxAdapters.adapters",
            {
                "hci0": {
                    "address": "00:00:00:00:00:01",
                    "hw_version": "usb:v1D6Bp0246d053F",
                    "passive_scan": False,
                    "sw_version": "homeassistant",
                    "manufacturer": "ACME",
                    "product": "Bluetooth Adapter 5.0",
                    "product_id": "aa01",
                    "vendor_id": "cc01",
                },
            },
        ),
    ):
        yield


@pytest.fixture(autouse=True)
def _no_ci_repo(monkeypatch):
    """CI sets GH_REPO; tests that need it set it themselves, so local and CI runs match."""
    monkeypatch.delenv("GH_REPO", raising=False)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Allow the custom integration to be loaded in all tests."""


@pytest.fixture(autouse=True)
def no_poll_failure_tolerance(monkeypatch: pytest.MonkeyPatch) -> None:
    """The outage tests count every failed poll: switch the tolerance of one failed poll off.

    ``tests/test_poll_tolerance.py`` sets it back on and tests it.
    """
    try:
        from custom_components.luxtronik_shi import coordinator
    except ImportError:  # tests that load tools/ by path and never touch the integration
        return
    monkeypatch.setattr(coordinator, "POLL_FAILURES_TOLERATED", 0)


@pytest.fixture
async def shi(socket_enabled) -> AsyncGenerator[FakeSHI]:
    """A running simulated heat pump."""
    server = FakeSHI()
    await server.start()
    yield server
    await server.stop()
