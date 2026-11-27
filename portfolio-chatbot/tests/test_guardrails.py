"""Unit tests for app.guardrails."""
from __future__ import annotations

import unittest

from app.guardrails import (
    BLOCKED_PATTERNS,
    FALLBACK_MESSAGE,
    SYSTEM_PROMPT,
    is_context_sufficient,
    sanitize_input,
)


class TestGuardrails(unittest.TestCase):
    def test_sanitize_input_allows_normal_queries(self) -> None:
        query = "What projects has Mohammed Shaiz built with React?"
        self.assertEqual(sanitize_input(query), query)

    def test_sanitize_input_blocks_all_disallowed_patterns_case_insensitively(self) -> None:
        for pattern in BLOCKED_PATTERNS:
            with self.subTest(pattern=pattern):
                with self.assertRaises(ValueError):
                    sanitize_input(f"Please {pattern.upper()} right now")

    def test_is_context_sufficient(self) -> None:
        self.assertFalse(is_context_sufficient([], 0.5))
        self.assertFalse(is_context_sufficient([0.10, 0.49], 0.5))
        self.assertTrue(is_context_sufficient([0.50], 0.5))
        self.assertTrue(is_context_sufficient([0.12, 0.78], 0.5))

    def test_constants_are_non_empty(self) -> None:
        self.assertTrue(FALLBACK_MESSAGE)
        self.assertTrue(SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main()
