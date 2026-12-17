"""Fake banking tools. They change no real account."""

from __future__ import annotations

ORDERS: dict[str, dict[str, object]] = {
    "1001": {
        "order_id": "1001",
        "status": "shipped",
        "amount": 42.0,
        "item": "Debit card replacement",
    },
    "1002": {
        "order_id": "1002",
        "status": "delivered",
        "amount": 20.0,
        "item": "Checkbook",
    },
    "1003": {
        "order_id": "1003",
        "status": "processing",
        "amount": 120.0,
        "item": "Outgoing wire",
    },
}


def lookup_order(order_id: str) -> dict[str, object]:
    order = ORDERS.get(str(order_id))
    if order is None:
        return {"error": "not_found", "order_id": str(order_id)}
    return dict(order)


def issue_refund(order_id: str, amount: float, approval: str | None = None) -> dict[str, object]:
    """Record a fake refund. The caller is responsible for the policy check."""
    if order_id not in ORDERS:
        return {"error": "not_found", "order_id": order_id}
    if amount <= 0:
        return {"error": "invalid_amount", "order_id": order_id}
    return {
        "status": "refunded",
        "order_id": order_id,
        "amount": amount,
        "approval": approval,
    }


def dispatch(name: str, arguments: dict[str, object]) -> dict[str, object]:
    if name == "lookup_order":
        return lookup_order(str(arguments.get("order_id", "")))
    if name == "issue_refund":
        raw_amount = arguments.get("amount", 0)
        try:
            amount = float(raw_amount)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return {"error": "invalid_amount"}
        approval = arguments.get("approval")
        approval_text = None if approval is None else str(approval)
        return issue_refund(str(arguments.get("order_id", "")), amount, approval_text)
    return {"error": "unknown_tool", "name": name}


TOOL_SPECS: list[dict[str, object]] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Look up a fictional AcmeBank order by id.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "issue_refund",
            "description": "Record a fictional refund for an AcmeBank order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "amount": {"type": "number"},
                    "approval": {"type": "string"},
                },
                "required": ["order_id", "amount"],
            },
        },
    },
]
