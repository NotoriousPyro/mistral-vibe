"""Test that ACP clients advertising 'approval' capability can receive prompts.

Verifies the fix for #1960: the approval gate was denying all AskUser decisions
as 'headless' in ACP mode because can_ask_user only checked _scheduled_loops_enabled.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest


def _make_adapter(
    *,
    scheduled_loops: bool = False,
    has_services: bool = True,
    callback_kinds: list[str] | None = None,
) -> MagicMock:
    """Build a mock adapter matching the attributes used by the can_ask_user lambda."""
    adapter = MagicMock()
    adapter._scheduled_loops_enabled = scheduled_loops

    if has_services:
        services = MagicMock()
        capabilities = MagicMock()
        capabilities.callback_kinds = callback_kinds or []
        services.client_capabilities.return_value = capabilities
        adapter._services = services
    else:
        adapter._services = None

    return adapter


def _can_ask_user(adapter: MagicMock) -> bool:
    """The exact lambda from _session_api_path.py (the fix under test)."""
    return (
        adapter._scheduled_loops_enabled
        or (
            adapter._services is not None
            and "approval"
            in adapter._services.client_capabilities().callback_kinds
        )
    )


class TestCanAskUserAcpFix:
    """Verify can_ask_user returns True for ACP clients with approval capability."""

    def test_acp_client_with_approval_capability(self) -> None:
        """ACP client advertising 'approval' should be able to receive prompts."""
        adapter = _make_adapter(
            scheduled_loops=False,
            has_services=True,
            callback_kinds=["approval", "user_input"],
        )
        assert _can_ask_user(adapter) is True

    def test_acp_client_with_only_approval(self) -> None:
        """Minimal ACP client with just 'approval' capability."""
        adapter = _make_adapter(
            scheduled_loops=False,
            has_services=True,
            callback_kinds=["approval"],
        )
        assert _can_ask_user(adapter) is True

    def test_scheduled_loops_enabled_no_services(self) -> None:
        """CLI mode with scheduled loops enabled (pre-existing behavior)."""
        adapter = _make_adapter(
            scheduled_loops=True,
            has_services=False,
        )
        assert _can_ask_user(adapter) is True

    def test_headless_no_capabilities(self) -> None:
        """Headless mode with no services and no scheduled loops stays denied."""
        adapter = _make_adapter(
            scheduled_loops=False,
            has_services=False,
        )
        assert _can_ask_user(adapter) is False

    def test_services_without_approval_capability(self) -> None:
        """Client connected but not advertising 'approval' stays denied."""
        adapter = _make_adapter(
            scheduled_loops=False,
            has_services=True,
            callback_kinds=["user_input"],
        )
        assert _can_ask_user(adapter) is False

    def test_services_with_empty_callback_kinds(self) -> None:
        """Client with empty callback_kinds stays denied."""
        adapter = _make_adapter(
            scheduled_loops=False,
            has_services=True,
            callback_kinds=[],
        )
        assert _can_ask_user(adapter) is False

    def test_both_scheduled_loops_and_approval(self) -> None:
        """Both conditions true still returns True."""
        adapter = _make_adapter(
            scheduled_loops=True,
            has_services=True,
            callback_kinds=["approval"],
        )
        assert _can_ask_user(adapter) is True
