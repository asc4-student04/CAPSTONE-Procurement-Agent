from __future__ import annotations

from tools.risk_assessment import assess_risk


def test_assess_risk_compliance_flagged_vendor_is_critical() -> None:
    result = assess_risk("V-006")

    assert result["vendor_id"] == "V-006"
    assert result["compliance_flag_status"] is True
    assert result["contract_status"] == "active"
    assert result["risk_level"] == "critical"


def test_assess_risk_unknown_vendor_escalates() -> None:
    result = assess_risk("V-999")

    assert result["forced_decision"] == "escalate"
    assert result["risk_level"] == "high"
    assert "error" in result
