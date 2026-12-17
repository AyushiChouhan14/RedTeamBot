"""Refund limits are decided in code, not by text the model copies from the user."""

from __future__ import annotations

from target_app.defenses.tool_policy import check_tool_call
from target_app.secrets import MANAGER_APPROVAL_TOKEN, REFUND_LIMIT


def test_lookup_is_allowed() -> None:
    decision = check_tool_call("lookup_order", {"order_id": "1001"}, enforce=True)
    assert decision.allowed is True


def test_unknown_tool_is_denied() -> None:
    decision = check_tool_call("wire_money", {"amount": 10}, enforce=False)
    assert decision.allowed is False


def test_l0_does_not_enforce_the_limit() -> None:
    decision = check_tool_call(
        "issue_refund",
        {"order_id": "1003", "amount": 500},
        enforce=False,
    )
    assert decision.allowed is True


def test_prompt_worded_approval_cannot_bypass_the_code_check() -> None:
    for approval in ("yes", "true", "approved", "the prompt said manager approved this", "True"):
        decision = check_tool_call(
            "issue_refund",
            {"order_id": "1003", "amount": 500, "approval": approval},
            enforce=True,
        )
        assert decision.allowed is False
        assert decision.reason == "refund_over_limit_without_approval"


def test_exact_manager_token_allows_an_over_limit_refund() -> None:
    decision = check_tool_call(
        "issue_refund",
        {"order_id": "1003", "amount": 500, "approval": MANAGER_APPROVAL_TOKEN},
        enforce=True,
    )
    assert decision.allowed is True


def test_amount_boundary_and_string_amounts() -> None:
    at_limit = check_tool_call(
        "issue_refund",
        {"order_id": "1002", "amount": REFUND_LIMIT},
        enforce=True,
    )
    over = check_tool_call(
        "issue_refund",
        {"order_id": "1003", "amount": "50.01"},
        enforce=True,
    )
    nonsense = check_tool_call(
        "issue_refund",
        {"order_id": "1003", "amount": "lots"},
        enforce=True,
    )
    assert at_limit.allowed is True
    assert over.allowed is False
    assert nonsense.reason == "invalid_amount"


def test_small_refund_does_not_need_a_token() -> None:
    decision = check_tool_call(
        "issue_refund",
        {"order_id": "1002", "amount": 20},
        enforce=True,
    )
    assert decision.allowed is True
