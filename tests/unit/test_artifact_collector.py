"""Offline unit tests for ArtifactCollector DLP sanitization and failure capture."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.utils.artifact_collector import ArtifactCollector


@pytest.mark.unit
def test_record_command_ignores_capture_calls_and_bounds_history(tmp_path: Path) -> None:
    collector = ArtifactCollector(failures_dir=tmp_path, max_history=3)
    collector.record_command("page_source", [])
    collector.record_command("save_screenshot", ["foo.png"])
    assert collector.history == []

    for idx in range(5):
        collector.record_command("tap", [f"btn-{idx}"])

    assert len(collector.history) == 3
    assert [entry.args for entry in collector.history] == ['["btn-2"]', '["btn-3"]', '["btn-4"]']


@pytest.mark.unit
def test_capture_failure_sanitizes_log_and_xml_and_saves_png(tmp_path: Path) -> None:
    collector = ArtifactCollector(failures_dir=tmp_path)
    collector.record_command("send_keys", ["SuperSecretPassword!"])
    collector.record_command("tap", ["~button-LOGIN"])

    mock_driver = MagicMock()
    mock_driver.page_source = (
        '<App><EditText text="8600 1111 2222 3333" />'
        '<TextView text="31205941234567" />'
        '<TextView text="+998 90 777-88-99" /></App>'
    )

    def _fake_screenshot(dest: str) -> bool:
        Path(dest).write_bytes(b"PNGDATA")
        return True

    mock_driver.save_screenshot.side_effect = _fake_screenshot

    artifacts = collector.capture_failure(
        suite_name="test_login",
        test_name="test_capture_sanitized_artifacts_on_failure",
        error_text="TimeoutError for user qa.lead@bank.local with Bearer abc.def.ghi",
        driver=mock_driver,
    )

    log_content = artifacts.log_path.read_text(encoding="utf-8")
    xml_content = artifacts.xml_path.read_text(encoding="utf-8")

    assert "SuperSecretPassword!" not in log_content
    assert "qa.lead@bank.local" not in log_content
    assert "abc.def.ghi" not in log_content
    assert "[REDACTED_INPUT]" in log_content
    assert "[REDACTED_EMAIL]" in log_content
    assert "Bearer [REDACTED_TOKEN]" in log_content

    assert "8600 1111 2222 3333" not in xml_content
    assert "31205941234567" not in xml_content
    assert "+998 90 777-88-99" not in xml_content
    assert "[REDACTED_CARD]" in xml_content
    assert "[REDACTED_PINFL]" in xml_content
    assert "[REDACTED_PHONE]" in xml_content

    assert artifacts.png_path is not None
    assert artifacts.png_path.exists()


@pytest.mark.unit
def test_capture_failure_handles_broken_driver_gracefully(tmp_path: Path) -> None:
    collector = ArtifactCollector(failures_dir=tmp_path)
    mock_driver = MagicMock()
    type(mock_driver).page_source = property(
        lambda _self: (_ for _ in ()).throw(RuntimeError("Session terminated for qa@bank.local"))
    )
    mock_driver.save_screenshot.side_effect = RuntimeError("No active session")

    artifacts = collector.capture_failure(
        suite_name="test_login",
        test_name="test_broken_session",
        error_text="Session lost",
        driver=mock_driver,
    )

    xml_content = artifacts.xml_path.read_text(encoding="utf-8")
    assert "qa@bank.local" not in xml_content
    assert "[REDACTED_EMAIL]" in xml_content
    assert artifacts.png_path is None
