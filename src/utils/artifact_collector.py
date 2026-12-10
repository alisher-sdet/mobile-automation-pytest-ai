"""Failure artifact collector producing DLP-sanitized .log, .xml, and .png files."""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from src.utils.sanitizer import Sanitizer

IGNORED_COMMANDS: Final[frozenset[str]] = frozenset(
    {
        "page_source",
        "get_page_source",
        "save_screenshot",
        "get_screenshot_as_file",
        "get_screenshot_as_png",
        "get_screenshot_as_base64",
    }
)


@dataclass(frozen=True, slots=True)
class CommandEntry:
    """Single sanitized Appium/screen action recorded during test execution."""

    timestamp: str
    command: str
    args: str


@dataclass(frozen=True, slots=True)
class CapturedArtifacts:
    """Paths to DLP-sanitized artifacts produced for a failed test."""

    log_path: Path
    xml_path: Path
    png_path: Path | None


class ArtifactCollector:
    """Collects bounded command history and writes DLP-sanitized failure artifacts."""

    DEFAULT_FAILURES_DIR: Final[Path] = Path("artifacts/failures")
    MAX_HISTORY: Final[int] = 25

    def __init__(self, failures_dir: Path | None = None, max_history: int = MAX_HISTORY) -> None:
        self._failures_dir = failures_dir or self.DEFAULT_FAILURES_DIR
        self._history: deque[CommandEntry] = deque(maxlen=max_history)

    @property
    def history(self) -> list[CommandEntry]:
        """Return a snapshot of the recorded command history."""
        return list(self._history)

    def reset_history(self) -> None:
        """Clear recorded command trace before each test."""
        self._history.clear()

    def record_command(self, command_name: str, args: Sequence[Any] = ()) -> None:
        """Record a sanitized command entry unless it is an artifact-capture call."""
        if command_name in IGNORED_COMMANDS:
            return

        entry = CommandEntry(
            timestamp=datetime.now(UTC).isoformat(),
            command=command_name,
            args=Sanitizer.sanitize_command_args(command_name, list(args)),
        )
        self._history.append(entry)

    @staticmethod
    def sanitize_file_name(test_name: str) -> str:
        """Normalize pytest test name into a safe, concise artifact filename stem."""
        cleaned = re.sub(r"^test_", "", test_name.strip(), flags=re.IGNORECASE)
        cleaned = re.sub(r"[^a-z0-9_-]+", "_", cleaned.lower())
        cleaned = cleaned.strip("_") or "failed_test"
        return cleaned[:50]

    def capture_failure(
        self,
        suite_name: str,
        test_name: str,
        error_text: str,
        driver: Any | None = None,
    ) -> CapturedArtifacts:
        """Capture and DLP-sanitize failure log, XML page source, and PNG screenshot."""
        self._failures_dir.mkdir(parents=True, exist_ok=True)
        base_name = self.sanitize_file_name(test_name)

        log_path = self._failures_dir / f"{base_name}.log"
        xml_path = self._failures_dir / f"{base_name}.xml"
        png_path = self._failures_dir / f"{base_name}.png"

        trace_lines = [
            f"  [{entry.timestamp}] {entry.command}({entry.args})" for entry in self._history
        ]
        first_line = error_text.strip().splitlines()[0] if error_text.strip() else "Unknown error"

        raw_log_lines = [
            f"Suite: {suite_name}",
            f"Test:  {test_name}",
            f"Timestamp: {datetime.now(UTC).isoformat()}",
            f"Error Message: {first_line}",
            "",
            f"=== Recent Appium Command Trace (Last {len(trace_lines)}) ===",
            *(trace_lines or ["  <no commands recorded>"]),
            "",
            "=== Stack Trace ===",
            error_text,
        ]
        log_path.write_text(Sanitizer.sanitize_text("\n".join(raw_log_lines)), encoding="utf-8")

        if driver is not None:
            try:
                page_source = driver.page_source
                xml_path.write_text(Sanitizer.sanitize_text(page_source), encoding="utf-8")
            except Exception as exc:  # noqa: BLE001
                safe_err = Sanitizer.sanitize_text(str(exc))
                xml_path.write_text(
                    f"<!-- Failed to capture page_source: {safe_err} -->",
                    encoding="utf-8",
                )

            saved_png: Path | None = None
            try:
                if driver.save_screenshot(str(png_path)):
                    saved_png = png_path
            except Exception:  # noqa: BLE001
                saved_png = None
        else:
            xml_path.write_text("<!-- No active driver session -->", encoding="utf-8")
            saved_png = None

        return CapturedArtifacts(log_path=log_path, xml_path=xml_path, png_path=saved_png)
