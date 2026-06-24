"""Policy compliance tool for evaluating purchase requests against all policies."""

from __future__ import annotations

from data import loader
from models import PurchaseRequest


def _error_result(error_type: str, message: str) -> dict[str, object]:
    """Build a typed error response for policy compliance failures."""
    return {
        "violations": [],
        "violation_count": 0,
        "aggregate_forced_decision": "escalate",
        "error": message,
        "error_type": error_type,
    }


def check_policy_compliance(purchase_request: PurchaseRequest) -> dict[str, object]:
    """Evaluate a purchase request against all eight procurement policies.

    Args:
        purchase_request: The validated purchase request to evaluate.

    Returns:
        A dictionary with:
        - ``violations``: A list of violation entries containing ``policy_id``,
          ``rule_description``, and ``forced_decision`` (deny or escalate).
        - ``violation_count``: Number of violations.
        - ``aggregate_forced_decision``: ``escalate`` if any violation escalates,
          otherwise ``deny`` when one or more deny violations exist, otherwise ``none``.
    """
    try:
        policies = loader.load_policies()
        vendors = loader.load_vendors()
        budgets = loader.load_budgets()
    except FileNotFoundError as exc:
        return _error_result("file_not_found", f"Policy data could not be loaded: {exc}")
    except KeyError as exc:
        return _error_result("key_error", f"Policy data is missing a required key: {exc}")
    except Exception as exc:
        return _error_result("unexpected_error", f"Unexpected policy compliance error: {exc}")

    try:
        vendor = next(
            (item for item in vendors if item.get("vendor_id") == purchase_request.vendor_id),
            None,
        )
        budget = next(
            (item for item in budgets if item.get("cost_center_id") == purchase_request.cost_center_id),
            None,
        )
    except KeyError as exc:
        return _error_result("key_error", f"Policy data is missing a required key: {exc}")
    except Exception as exc:
        return _error_result("unexpected_error", f"Unexpected policy compliance error: {exc}")

    violations: list[dict[str, str]] = []

    try:
        for policy in policies:
            policy_id = str(policy.get("policy_id", ""))

            if policy_id == "POL-001":
                covered_categories = set(policy.get("affected_categories", []))
                threshold = float(policy.get("threshold_amount", 0.0))
                if (
                    purchase_request.category in covered_categories
                    and purchase_request.total_amount > threshold
                ):
                    conflicts = [
                        item for item in vendors
                        if item.get("vendor_id") != purchase_request.vendor_id
                        and item.get("category") == purchase_request.category
                        and item.get("contract_status") == "active"
                    ]
                    requested_vendor_active = (
                        vendor is not None
                        and vendor.get("contract_status") == "active"
                        and vendor.get("category") == purchase_request.category
                    )
                    if conflicts and not requested_vendor_active:
                        violations.append(
                            {
                                "policy_id": "POL-001",
                                "rule_description": (
                                    "Purchase exceeds the POL-001 single-source threshold in a "
                                    "contracted category and does not use a contracted vendor."
                                ),
                                "forced_decision": "deny",
                            }
                        )

            elif policy_id == "POL-002":
                lower = float(policy.get("threshold_amount", 0.0))
                upper = float(policy.get("upper_threshold", lower))
                if lower <= purchase_request.total_amount <= upper:
                    violations.append(
                        {
                            "policy_id": "POL-002",
                            "rule_description": (
                                "Request amount falls in the manager approval range and requires "
                                "manager review before processing."
                            ),
                            "forced_decision": "escalate",
                        }
                    )

            elif policy_id == "POL-003":
                threshold = float(policy.get("threshold_amount", 0.0))
                if purchase_request.total_amount >= threshold:
                    violations.append(
                        {
                            "policy_id": "POL-003",
                            "rule_description": (
                                "Request amount meets or exceeds director approval threshold and "
                                "must be escalated."
                            ),
                            "forced_decision": "escalate",
                        }
                    )

            elif policy_id == "POL-004":
                if purchase_request.category in set(policy.get("affected_categories", [])):
                    violations.append(
                        {
                            "policy_id": "POL-004",
                            "rule_description": (
                                "Catering purchases are prohibited under corporate spend controls."
                            ),
                            "forced_decision": "deny",
                        }
                    )

            elif policy_id == "POL-005":
                if vendor is not None and vendor.get("contract_status") == "expired":
                    violations.append(
                        {
                            "policy_id": "POL-005",
                            "rule_description": (
                                "Vendor has an expired contract and purchases cannot proceed until "
                                "renewal is complete."
                            ),
                            "forced_decision": "deny",
                        }
                    )

            elif policy_id == "POL-006":
                if vendor is not None and bool(vendor.get("compliance_flag", False)):
                    violations.append(
                        {
                            "policy_id": "POL-006",
                            "rule_description": (
                                "Vendor is compliance-flagged and requires Legal and Compliance "
                                "review before approval."
                            ),
                            "forced_decision": "escalate",
                        }
                    )

            elif policy_id == "POL-007":
                if (
                    purchase_request.category in set(policy.get("affected_categories", []))
                    and purchase_request.quantity > 40
                    and not (
                        vendor is not None
                        and vendor.get("contract_status") == "active"
                        and vendor.get("category") == "staffing"
                    )
                ):
                    violations.append(
                        {
                            "policy_id": "POL-007",
                            "rule_description": (
                                "Staffing engagement exceeding 40 hours must use contracted "
                                "staffing vendor."
                            ),
                            "forced_decision": "deny",
                        }
                    )

            elif policy_id == "POL-008":
                remaining = float(budget.get("remaining", 0.0)) if budget is not None else 0.0
                if purchase_request.total_amount > remaining:
                    violations.append(
                        {
                            "policy_id": "POL-008",
                            "rule_description": (
                                "Request exceeds remaining cost center budget and cannot be "
                                "approved."
                            ),
                            "forced_decision": "deny",
                        }
                    )
    except KeyError as exc:
        return _error_result("key_error", f"Policy data is missing a required key: {exc}")
    except Exception as exc:
        return _error_result("unexpected_error", f"Unexpected policy compliance error: {exc}")

    if any(item["forced_decision"] == "escalate" for item in violations):
        aggregate_forced_decision = "escalate"
    elif violations:
        aggregate_forced_decision = "deny"
    else:
        aggregate_forced_decision = "none"

    return {
        "violations": violations,
        "violation_count": len(violations),
        "aggregate_forced_decision": aggregate_forced_decision,
    }
