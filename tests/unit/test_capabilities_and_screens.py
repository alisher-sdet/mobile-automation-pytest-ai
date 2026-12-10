"""Offline unit tests for capabilities resolution and DLP-safe Screen Object wrappers."""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.config.capabilities import build_driver_options, get_app_id, resolve_app_path
from src.screens.login_screen import LoginScreen
from src.utils.artifact_collector import ArtifactCollector


@pytest.mark.unit
def test_resolve_app_path_uses_shared_portfolio_binaries() -> None:
    android_apk = resolve_app_path("android")
    ios_app = resolve_app_path("ios")

    assert android_apk.name == "wdio-demo.apk"
    assert android_apk.exists()
    assert ios_app.name == "wdio-demo.app"
    assert ios_app.exists()


@pytest.mark.unit
def test_resolve_app_path_falls_back_to_home_portfolio(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_portfolio = tmp_path / "05_Portfolio"
    fake_apk = fake_portfolio / "mobile-automation-wdio-ai" / "apps" / "android" / "wdio-demo.apk"
    fake_apk.parent.mkdir(parents=True)
    fake_apk.write_bytes(b"APK")

    monkeypatch.delenv("APP_PATH", raising=False)
    monkeypatch.setattr(
        "src.config.capabilities.DEFAULT_APP_CANDIDATES",
        {
            "android": (tmp_path / "runner_work" / "wdio-demo.apk", fake_apk),
            "ios": (tmp_path / "runner_work" / "wdio-demo.app",),
        },
    )

    assert resolve_app_path("android") == fake_apk


@pytest.mark.unit
def test_resolve_app_path_raises_on_missing_override(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist.apk"
    with pytest.raises(FileNotFoundError):
        resolve_app_path("android", app_path_override=str(missing))


@pytest.mark.unit
def test_build_driver_options_for_android_and_ios() -> None:
    android_opts = build_driver_options("android")
    assert android_opts.platform_name == "Android"
    assert android_opts.automation_name == "UIAutomator2"
    assert android_opts.device_name == "Pixel_8"
    assert get_app_id("android") == "com.wdiodemoapp"

    ios_opts = build_driver_options("ios")
    assert ios_opts.platform_name == "iOS"
    assert ios_opts.automation_name == "XCUITest"
    assert ios_opts.device_name == "iPhone 16"
    assert ios_opts.platform_version == "18.6"
    assert get_app_id("ios") == "org.wdiodemoapp"


@pytest.mark.unit
def test_login_screen_masks_credentials_in_logs_and_command_trace(
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_driver = MagicMock()
    mock_driver.capabilities = {"platformName": "Android"}
    mock_element = MagicMock()
    mock_element.is_displayed.return_value = True

    monkeypatch.setattr(
        "src.screens.base_screen.WebDriverWait.until",
        lambda _self, _method: mock_element,
    )

    collector = ArtifactCollector(failures_dir=tmp_path)
    login_screen = LoginScreen(mock_driver, collector=collector)

    with caplog.at_level(logging.INFO):
        login_screen.login("qa.lead@bank.local", "UltraSecretPass123!")

    assert "UltraSecretPass123!" not in caplog.text
    assert "qa.lead@bank.local" not in caplog.text
    assert "[REDACTED_INPUT]" in caplog.text
    assert "[REDACTED_EMAIL]" in caplog.text

    trace_args = " ".join(entry.args for entry in collector.history)
    assert "UltraSecretPass123!" not in trace_args
    assert "qa.lead@bank.local" not in trace_args
    assert "[REDACTED_INPUT]" in trace_args
