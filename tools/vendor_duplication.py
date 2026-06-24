"""Vendor duplication tool for POL-001 single-source conflict checks."""

from __future__ import annotations

from data import loader


def _error_result(vendor_id: str, category: str, amount: float, error_type: str, message: str) -> dict[str, object]:
    """Build a typed error response for vendor duplication failures."""
    return {
        "error": message,
        "error_type": error_type,
        "vendor_id": vendor_id,
        "category": category,
        "amount": amount,
        "conflicting_vendor_ids": [],
        "contract_details": [],
        "forced_decision": "escalate",
        "violation": False,
        "rationale": "Data unavailable for POL-001 check; escalate for manual review.",
    }


def check_vendor_duplication(
    vendor_id: str, category: str, amount: float
) -> dict[str, object]:
    """Detect active-contract vendor conflicts and apply POL-001 decision semantics.

    The tool checks whether other vendors already hold active contracts in the same
    category and applies POL-001 threshold behavior for decisions:
    - Above threshold in covered categories with conflicts -> deny
    - At/below threshold in covered categories with conflicts -> escalate

    Args:
        vendor_id: Vendor identifier from the purchase request.
        category: Purchase category from the purchase request.
        amount: Total request amount used for POL-001 threshold evaluation.

    Returns:
        A dictionary with:
        - ``vendor_id``: Requested vendor ID.
        - ``category``: Checked category.
        - ``amount``: Evaluated request amount.
        - ``conflicting_vendor_ids``: Active conflicting vendor IDs in same category.
        - ``contract_details``: Conflict contract records with vendor_id, contract_id,
          contract_status, and category.
        - ``forced_decision``: ``deny``, ``escalate``, or ``none``.
        - ``violation``: True when forced_decision is deny.
        - ``rationale``: Human-readable explanation including POL-001 logic.
        - ``error``: Present only when source data cannot be loaded.
    """
    try:
        vendors = loader.load_vendors()
        policies = loader.load_policies()
    except FileNotFoundError as exc:
        return _error_result(
            vendor_id,
            category,
            amount,
            "file_not_found",
            f"Vendor or policy data could not be loaded: {exc}",
        )
    except KeyError as exc:
        return _error_result(
            vendor_id,
            category,
            amount,
            "key_error",
            f"Vendor or policy data is missing a required key: {exc}",
        )
    except Exception as exc:
        return _error_result(
            vendor_id,
            category,
            amount,
            "unexpected_error",
            f"Unexpected vendor duplication check error: {exc}",
        )

    try:
        pol_001 = next((p for p in policies if p.get("policy_id") == "POL-001"), None)
        threshold = float(pol_001["threshold_amount"]) if pol_001 is not None else 25_000.00
        covered_categories = set(pol_001.get("affected_categories", [])) if pol_001 else set()
    except KeyError as exc:
        return _error_result(
            vendor_id,
            category,
            amount,
            "key_error",
            f"Vendor or policy data is missing a required key: {exc}",
        )
    except Exception as exc:
        return _error_result(
            vendor_id,
            category,
            amount,
            "unexpected_error",
            f"Unexpected vendor duplication check error: {exc}",
        )

    conflicts = [
        vendor for vendor in vendors
        if vendor.get("vendor_id") != vendor_id
        and vendor.get("category") == category
        and vendor.get("contract_status") == "active"
    ]

    conflicting_vendor_ids = [str(vendor["vendor_id"]) for vendor in conflicts]
    contract_details = [
        {
            "vendor_id": str(vendor["vendor_id"]),
            "contract_id": str(vendor.get("contract_id", "")),
            "contract_status": str(vendor.get("contract_status", "")),
            "category": str(vendor.get("category", "")),
        }
        for vendor in conflicts
    ]

    if not conflicts:
        return {
            "vendor_id": vendor_id,
            "category": category,
            "amount": amount,
            "conflicting_vendor_ids": [],
            "contract_details": [],
            "forced_decision": "none",
            "violation": False,
            "rationale": "No active contract conflicts found in the requested category.",
        }

    if category not in covered_categories:
        return {
            "vendor_id": vendor_id,
            "category": category,
            "amount": amount,
            "conflicting_vendor_ids": conflicting_vendor_ids,
            "contract_details": contract_details,
            "forced_decision": "none",
            "violation": False,
            "rationale": (
                "Active contract conflicts exist, but category is not covered by POL-001 "
                "single-source restrictions."
            ),
        }

    if amount > threshold:
        return {
            "vendor_id": vendor_id,
            "category": category,
            "amount": amount,
            "conflicting_vendor_ids": conflicting_vendor_ids,
            "contract_details": contract_details,
            "forced_decision": "deny",
            "violation": True,
            "rationale": (
                f"POL-001 applies: amount ${amount:,.2f} exceeds ${threshold:,.2f} in a "
                "contracted category with active conflicting vendor contracts."
            ),
        }

    return {
        "vendor_id": vendor_id,
        "category": category,
        "amount": amount,
        "conflicting_vendor_ids": conflicting_vendor_ids,
        "contract_details": contract_details,
        "forced_decision": "escalate",
        "violation": False,
        "rationale": (
            f"Conflicts found in a POL-001 category, but amount ${amount:,.2f} is at or below "
            f"${threshold:,.2f}; escalate for review instead of auto-deny."
        ),
    }
