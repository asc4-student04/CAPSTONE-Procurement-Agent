from __future__ import annotations

import os
from unittest.mock import patch

from agent import recommend_purchase
from models import PurchaseRequest

os.environ.setdefault("OPENAI_API_KEY", "test-key")


def _base_request(**overrides: object) -> PurchaseRequest:
    """Build a valid baseline request and allow targeted field overrides for tests."""
    payload = {
        "request_id": "REQ-ERR",
        "requestor": "Error Handling Tester",
        "cost_center_id": "CC-001",
        "vendor_name": "BlueSky Cloud Solutions",
        "vendor_id": "V-002",
        "category": "software_licenses",
        "item_description": "Error handling verification request",
        "quantity": 1,
        "unit_price": 24000.0,
        "total_amount": 24000.0,
    }
    payload.update(overrides)
    return PurchaseRequest(**payload)


def test_recommend_purchase_handles_budget_loader_runtime_error() -> None:
    """Agent should return a surfaced escalation recommendation when budget load fails."""
    purchase_request = _base_request()

    with patch("data.loader.load_budgets", side_effect=RuntimeError("budget loader failure")):
        result = recommend_purchase(purchase_request)

    assert result.decision == "escalate"
    assert isinstance(result.rationale, str)
    assert result.rationale.strip()
    assert "failure" in result.rationale.lower() or "error" in result.rationale.lower()
    assert "budget" in result.rationale.lower()


def test_recommend_purchase_escalates_for_unknown_vendor_id() -> None:
    """Unknown vendor IDs should be escalated with vendor-not-found rationale context."""
    purchase_request = _base_request(
        request_id="REQ-UNKNOWN-VENDOR",
        vendor_id="V-999",
        vendor_name="Unknown Vendor",
    )

    result = recommend_purchase(purchase_request)

    assert result.decision == "escalate"
    assert isinstance(result.rationale, str)
    assert result.rationale.strip()
    assert "vendor" in result.rationale.lower()
    assert "v-999" in result.rationale.lower()
    assert "not found" in result.rationale.lower()