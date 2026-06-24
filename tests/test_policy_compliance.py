from __future__ import annotations

from models import PurchaseRequest
from tools.policy_compliance import check_policy_compliance


def _request(**overrides: object) -> PurchaseRequest:
    base = {
        "request_id": "REQ-TST",
        "requestor": "Test User",
        "cost_center_id": "CC-005",
        "vendor_name": "Summit Catering Co.",
        "vendor_id": "V-017",
        "category": "catering",
        "item_description": "Test purchase",
        "quantity": 1,
        "unit_price": 3200.0,
        "total_amount": 3200.0,
    }
    base.update(overrides)
    return PurchaseRequest(**base)


def test_pol_004_catering_prohibition_req_009_style() -> None:
    request = _request(
        request_id="REQ-009",
        vendor_name="Summit Catering Co.",
        vendor_id="V-017",
        category="catering",
        total_amount=3200.0,
        unit_price=3200.0,
    )

    result = check_policy_compliance(request)

    pol_004 = [item for item in result["violations"] if item["policy_id"] == "POL-004"]
    assert len(pol_004) == 1
    assert pol_004[0]["forced_decision"] == "deny"
    assert "rule_description" in pol_004[0]


def test_pol_002_manager_approval_threshold() -> None:
    request = _request(
        request_id="REQ-002",
        cost_center_id="CC-004",
        vendor_name="Pinnacle Hardware",
        vendor_id="V-005",
        category="hardware",
        total_amount=38400.0,
        unit_price=3200.0,
        quantity=12,
    )

    result = check_policy_compliance(request)

    pol_002 = [item for item in result["violations"] if item["policy_id"] == "POL-002"]
    assert len(pol_002) == 1
    assert pol_002[0]["forced_decision"] == "escalate"
    assert "rule_description" in pol_002[0]


def test_pol_005_expired_contract_req_007() -> None:
    request = _request(
        request_id="REQ-007",
        cost_center_id="CC-010",
        vendor_name="Crestview Print and Media",
        vendor_id="V-010",
        category="marketing_materials",
        total_amount=5400.0,
        unit_price=5400.0,
    )

    result = check_policy_compliance(request)

    pol_005 = [item for item in result["violations"] if item["policy_id"] == "POL-005"]
    assert len(pol_005) == 1
    assert pol_005[0]["forced_decision"] == "deny"
    assert "rule_description" in pol_005[0]
