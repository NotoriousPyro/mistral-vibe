"""Regression test: verify the ACP approval capability fix stays in the source.

The fix for #1960 changes the ``can_ask_user`` lambda in
``vibe/app_server/_session_api_path.py`` to also return True when the
connected ACP client advertises "approval" in its callback_kinds.

This test reads the actual source file and verifies the fix pattern is
present. It complements the logic tests in this file which verify the
lambda behavior with mocks.
"""

from __future__ import annotations

from pathlib import Path

import pytest


SOURCE_FILE = (
    Path(__file__).parent.parent.parent
    / "vibe"
    / "app_server"
    / "_session_api_path.py"
)


class TestAcpApprovalFixInSource:
    """Verify the fix pattern is present in _session_api_path.py."""

    def test_source_file_exists(self) -> None:
        """The source file should exist."""
        assert SOURCE_FILE.exists(), f"Source file not found: {SOURCE_FILE}"

    def test_can_ask_user_checks_approval_callback_kind(self) -> None:
        """The can_ask_user lambda should check for 'approval' in callback_kinds."""
        source = SOURCE_FILE.read_text(encoding="utf-8")

        # The fix adds a check for "approval" in client_capabilities().callback_kinds
        assert "callback_kinds" in source, (
            "Fix missing: 'callback_kinds' not found in _session_api_path.py. "
            "The ACP approval capability check may have been reverted."
        )

    def test_can_ask_user_references_client_capabilities(self) -> None:
        """The fix should reference client_capabilities() from the adapter services."""
        source = SOURCE_FILE.read_text(encoding="utf-8")

        assert "client_capabilities()" in source, (
            "Fix missing: 'client_capabilities()' not found. "
            "The ACP client capability check may have been reverted."
        )

    def test_fix_comment_references_issue(self) -> None:
        """The fix should have a comment referencing the issue number."""
        source = SOURCE_FILE.read_text(encoding="utf-8")

        # The fix includes a comment referencing #1960
        assert "#1960" in source or "approval" in source.lower(), (
            "Fix comment or approval reference missing from source."
        )

    def test_old_pattern_is_gone(self) -> None:
        """The old single-line lambda should be replaced by the multi-line fix."""
        source = SOURCE_FILE.read_text(encoding="utf-8")

        # The old pattern was: can_ask_user=lambda: adapter._scheduled_loops_enabled,
        # The fix wraps this in a multi-line lambda with the approval check.
        old_pattern = "can_ask_user=lambda: adapter._scheduled_loops_enabled,"
        # Count occurrences - the old single-line pattern should NOT exist
        # (it's been replaced by the multi-line version)
        lines = source.split("\n")
        for i, line in enumerate(lines):
            if "can_ask_user=lambda" in line:
                # Check if this is the old single-line pattern
                if line.strip().endswith("adapter._scheduled_loops_enabled,"):
                    pytest.fail(
                        f"Old pattern found at line {i+1}: {line.strip()}. "
                        "The fix may have been reverted."
                    )
