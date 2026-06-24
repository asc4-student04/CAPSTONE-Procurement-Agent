"""Budget check tool for procurement request pre-screening."""

from __future__ import annotations

from data import loader


def _error_result(
    cost_center_id: str,
    requested_amount: float,
    error_type: str,
    message: str,
) -> dict[str, object]:
    """Build a typed error response for budget tool failures."""
    return {
        "error": message,
        "error_type": error_type,
        "forced_decision": "escalate",
        "within_budget": False,
        "cost_center_id": cost_center_id,
        "requested_amount": requested_amount,
        "remaining_budget": 0.0,
        "overage": requested_amount,
    }


def check_budget(cost_center_id: str, requested_amount: float) -> dict[str, object]:
    """Evaluate whether a request amount fits within a cost center's remaining budget.

    This tool loads budget records through ``data.loader.load_budgets`` and checks the
    provided ``cost_center_id`` against the remaining budget amount.

    Args:
        cost_center_id: Cost center identifier from the purchase request.
        requested_amount: Total amount requested for purchase.

    Returns:
        A dictionary containing:
        - ``within_budget``: ``True`` when request is within remaining budget.
        - ``cost_center_id``: The evaluated cost center ID.
        - ``requested_amount``: Requested purchase amount.
        - ``remaining_budget``: Remaining budget for the cost center.
        - ``overage``: Amount above remaining budget (0.0 when within budget).
        - ``error``: Present only when budget data cannot be loaded or cost center is unknown.
    """
    try:
        budgets = loader.load_budgets()
    except FileNotFoundError as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "file_not_found",
            f"Budget data could not be loaded: {exc}",
        )
    except KeyError as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "key_error",
            f"Budget data schema is missing a required key: {exc}",
        )
    except Exception as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "unexpected_error",
            f"Unexpected budget check error: {exc}",
        )

    try:
        budget = next((item for item in budgets if item["cost_center_id"] == cost_center_id), None)
    except KeyError as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "key_error",
            f"Budget data schema is missing a required key: {exc}",
        )
    except Exception as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "unexpected_error",
            f"Unexpected budget check error: {exc}",
        )
    if budget is None:
        return _error_result(
            cost_center_id,
            requested_amount,
            "key_error",
            f"Cost center '{cost_center_id}' not found in budget data.",
        )

    try:
        remaining_budget = float(budget["remaining"])
        overage = max(0.0, requested_amount - remaining_budget)
    except KeyError as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "key_error",
            f"Budget data schema is missing a required key: {exc}",
        )
    except Exception as exc:
        return _error_result(
            cost_center_id,
            requested_amount,
            "unexpected_error",
            f"Unexpected budget check error: {exc}",
        )

    return {
        "within_budget": overage == 0.0,
        "cost_center_id": cost_center_id,
        "requested_amount": requested_amount,
        "remaining_budget": remaining_budget,
        "overage": round(overage, 2),
    }
