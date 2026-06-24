from __future__ import annotations

from tools.budget import check_budget


def test_check_budget_within_and_over_budget_for_cc003() -> None:
    """CC-003 should pass when within $6,900 and fail when exceeding it."""
    within_result = check_budget("CC-003", 6_500.00)
    assert within_result["within_budget"] is True
    assert within_result["overage"] == 0.0
    assert within_result["remaining_budget"] == 6_900.00

    over_result = check_budget("CC-003", 11_200.00)
    assert over_result["within_budget"] is False
    assert over_result["overage"] == 4_300.00
    assert over_result["remaining_budget"] == 6_900.00
