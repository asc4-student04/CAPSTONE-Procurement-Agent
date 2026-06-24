"""Risk assessment tool for procurement vendor evaluation."""

from __future__ import annotations

from data import loader


def _error_result(vendor_id: str, error_type: str, message: str) -> dict[str, object]:
    """Build a typed error response for risk assessment failures."""
    return {
        "vendor_id": vendor_id,
        "compliance_flag_status": False,
        "contract_status": "unknown",
        "risk_level": "high",
        "forced_decision": "escalate",
        "error": message,
        "error_type": error_type,
    }


def assess_risk(vendor_id: str) -> dict[str, object]:
    """Return a vendor risk profile derived from compliance and contract status.

    Args:
        vendor_id: Vendor identifier from the purchase request.

    Returns:
        A dictionary containing:
        - ``vendor_id``: Input vendor identifier.
        - ``compliance_flag_status``: Vendor compliance flag state.
        - ``contract_status``: Vendor contract status.
        - ``risk_level``: One of ``low``, ``medium``, ``high``, ``critical``.
        - ``forced_decision``: ``escalate`` for unknown vendors, otherwise ``none``.
        - ``error``: Present only when the vendor cannot be found.
    """
    try:
        vendors = loader.load_vendors()
        vendor = next((item for item in vendors if item.get("vendor_id") == vendor_id), None)
    except FileNotFoundError as exc:
        return _error_result(vendor_id, "file_not_found", f"Vendor data could not be loaded: {exc}")
    except KeyError as exc:
        return _error_result(vendor_id, "key_error", f"Vendor data is missing a required key: {exc}")
    except Exception as exc:
        return _error_result(vendor_id, "unexpected_error", f"Unexpected risk assessment error: {exc}")

    if vendor is None:
        return {
            "vendor_id": vendor_id,
            "compliance_flag_status": False,
            "contract_status": "unknown",
            "risk_level": "high",
            "forced_decision": "escalate",
            "error": f"Vendor '{vendor_id}' not found in vendor data.",
        }

    compliance_flag = bool(vendor.get("compliance_flag", False))
    contract_status = str(vendor.get("contract_status", "none"))

    if compliance_flag:
        risk_level = "critical"
    elif contract_status == "expired":
        risk_level = "high"
    elif contract_status == "none":
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "vendor_id": vendor_id,
        "compliance_flag_status": compliance_flag,
        "contract_status": contract_status,
        "risk_level": risk_level,
        "forced_decision": "none",
    }
