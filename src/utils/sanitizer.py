"""Centralized Defense-in-Depth DLP sanitizer for logs, XML dumps, and command traces."""

from __future__ import annotations

import json
import re
from typing import Any, Final

# Pre-compiled DLP patterns matching banking/fintech standards and ai-test-failure-analyzer
DLP_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    # Bearer & JWT tokens
    (
        re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
        "Bearer [REDACTED_TOKEN]",
    ),
    (
        re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
        "[REDACTED_JWT]",
    ),
    # Secrets, passwords, OTP, PIN, CVV, CVC in logs/JSON/XML
    (
        re.compile(
            r"""(["']?(?:password|passwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|otp|pin|cvv|cvc)["']?\s*[:=]\s*["']?)([^"'\s,}\]]+)""",
            re.IGNORECASE,
        ),
        r"\1[REDACTED_SECRET]",
    ),
    # 16-digit card numbers (Uzcard 8600, Humo 9860, Visa, Mastercard with optional spaces/dashes)
    (
        re.compile(r"\b(?:\d{4}[\s-]?){3}\d{4}\b"),
        "[REDACTED_CARD]",
    ),
    # Uzbekistan phone numbers (+998 XX XXX-XX-XX)
    (
        re.compile(r"\+998[\s-]?\(?\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b"),
        "[REDACTED_PHONE]",
    ),
    # 14-digit PINFL in mobile XML attributes (text, value, label, content-desc)
    (
        re.compile(
            r"""((?:text|value|label|content-desc)=["'])\d{14}(["'])""",
            re.IGNORECASE,
        ),
        r"\1[REDACTED_PINFL]\2",
    ),
    # Explicit PINFL key-value pairs in logs/JSON
    (
        re.compile(r"""(["']?pinfl["']?\s*[:=]\s*["']?)\d{14}(["']?)""", re.IGNORECASE),
        r"\1[REDACTED_PINFL]\2",
    ),
    # Email addresses
    (
        re.compile(r"[\w.\-]+@[\w.\-]+\.\w+"),
        "[REDACTED_EMAIL]",
    ),
)

SENSITIVE_COMMANDS: Final[frozenset[str]] = frozenset(
    {
        "send_keys",
        "set_value",
        "set_text",
        "add_value",
        "keys",
        "elementSendKeys",
    }
)


class Sanitizer:
    """Defense-in-Depth DLP gate for sanitizing test inputs, traces, logs, and XML page sources."""

    @staticmethod
    def sanitize_text(text: str) -> str:
        """Mask PII, credentials, cards, tokens, and fintech identifiers in arbitrary text."""
        if not text:
            return text
        sanitized = text
        for pattern, replacement in DLP_PATTERNS:
            sanitized = pattern.sub(replacement, sanitized)
        return sanitized

    @classmethod
    def _sanitize_value(cls, value: Any) -> Any:
        if isinstance(value, str):
            return cls.sanitize_text(value)
        if isinstance(value, dict):
            return {k: cls._sanitize_value(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [cls._sanitize_value(item) for item in value]
        return value

    @classmethod
    def sanitize_command_args(cls, command_name: str, args: tuple[Any, ...] | list[Any]) -> str:
        """Redact sensitive input commands completely and sanitize all other command arguments."""
        if command_name in SENSITIVE_COMMANDS:
            return '["[REDACTED_INPUT]"]'

        sanitized_args = cls._sanitize_value(list(args))
        try:
            serialized = json.dumps(sanitized_args, ensure_ascii=False, default=str)
        except TypeError:
            serialized = str(sanitized_args)
        return cls.sanitize_text(serialized)

    @classmethod
    def mask_input_for_log(cls, text: str, *, is_sensitive: bool = False) -> str:
        """Return safe representation of text entered via send_keys wrapper for logging/Allure."""
        if is_sensitive:
            return "[REDACTED_INPUT]"
        return cls.sanitize_text(text)
