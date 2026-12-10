"""Offline unit tests for Defense-in-Depth DLP Sanitizer."""

from __future__ import annotations

import pytest

from src.utils.sanitizer import Sanitizer


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected_marker"),
    [
        ("Uzcard: 8600 1234 5678 9012", "[REDACTED_CARD]"),
        ("Humo: 9860-4321-8765-0001", "[REDACTED_CARD]"),
        ("Visa: 4111111111111111", "[REDACTED_CARD]"),
        ("Phone: +998 90 123-45-67", "[REDACTED_PHONE]"),
        ("Phone compact: +998935550199", "[REDACTED_PHONE]"),
        ("Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc123", "Bearer [REDACTED_TOKEN]"),
        ("JWT: eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U", "[REDACTED_JWT]"),
        ("password=SuperSecret123!", "password=[REDACTED_SECRET]"),
        ('{"otp": "482910", "cvv": "777"}', "[REDACTED_SECRET]"),
        ("User: senior.sdet@bank.local", "[REDACTED_EMAIL]"),
    ],
)
def test_sanitize_text_masks_sensitive_patterns(raw: str, expected_marker: str) -> None:
    sanitized = Sanitizer.sanitize_text(raw)
    assert expected_marker in sanitized


@pytest.mark.unit
def test_sanitize_text_masks_pinfl_in_mobile_xml() -> None:
    xml_dump = (
        '<hierarchy>'
        '<android.widget.EditText text="31205941234567" content-desc="pinfl-input" />'
        '<XCUIElementTypeTextField value="40101901234567" label="40101901234567" />'
        '</hierarchy>'
    )
    sanitized = Sanitizer.sanitize_text(xml_dump)
    assert "31205941234567" not in sanitized
    assert "40101901234567" not in sanitized
    assert sanitized.count("[REDACTED_PINFL]") == 3


@pytest.mark.unit
def test_sanitize_command_args_redacts_sensitive_commands() -> None:
    assert Sanitizer.sanitize_command_args("send_keys", ["MySecretPass999"]) == '["[REDACTED_INPUT]"]'
    assert Sanitizer.sanitize_command_args("set_value", ["8600 1234 5678 9012"]) == '["[REDACTED_INPUT]"]'

    non_sensitive = Sanitizer.sanitize_command_args("find_element", ["accessibility id", "qa@bank.local"])
    assert "qa@bank.local" not in non_sensitive
    assert "[REDACTED_EMAIL]" in non_sensitive


@pytest.mark.unit
def test_mask_input_for_log() -> None:
    assert Sanitizer.mask_input_for_log("SuperSecret123!", is_sensitive=True) == "[REDACTED_INPUT]"
    assert Sanitizer.mask_input_for_log("user@bank.local", is_sensitive=False) == "[REDACTED_EMAIL]"
