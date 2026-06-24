from __future__ import annotations

from tools.vendor_duplication import check_vendor_duplication


def test_req_008_detects_office_supply_conflicts_above_pol001_threshold() -> None:
    """REQ-008 should find V-001 and V-003 conflicts and force deny."""
    result = check_vendor_duplication("V-012", "office_supplies", 28_500.00)

    assert sorted(result["conflicting_vendor_ids"]) == ["V-001", "V-003"]
    assert result["forced_decision"] == "deny"
    assert result["violation"] is True

    detail_ids = sorted(detail["vendor_id"] for detail in result["contract_details"])
    assert detail_ids == ["V-001", "V-003"]
