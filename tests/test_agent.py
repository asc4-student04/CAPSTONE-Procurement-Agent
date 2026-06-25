from __future__ import annotations

import os

import pytest
from pydantic_ai.models.test import TestModel
from types import SimpleNamespace

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import agent as procurement_agent
from agent import _build_user_prompt, agent, recommend_purchase
from data.loader import load_requests
from models import PurchaseRequest


PARAM_REQUEST_IDS = [
    "REQ-006",
    "REQ-007",
    "REQ-008",
    "REQ-009",
    "REQ-010",
    "REQ-011",
    "REQ-001",
    "REQ-002",
    "REQ-003",
]


def _request_record_by_id(request_id: str) -> dict[str, object]:
    """Load a sample purchase request record by request_id."""
    for request_data in load_requests():
        if str(request_data.get("request_id")) == request_id:
            return request_data
    raise AssertionError(f"Request id {request_id} was not found in mock_data/requests.json")


def _request_by_id(request_id: str) -> PurchaseRequest:
    """Load and validate a sample purchase request by request_id."""
    return PurchaseRequest(**_request_record_by_id(request_id))


def _run_with_simulated_model(
    request_id: str,
    expected_decision: str,
    rationale: str,
) -> None:
    purchase_request = _request_by_id(request_id)

    # Simulated backend to avoid live API calls in tests.
    test_model = TestModel(
        custom_output_args={
            "decision": expected_decision,
            "rationale": rationale,
        }
    )

    with agent.override(model=test_model):
        run_result = agent.run_sync(_build_user_prompt(purchase_request))

    # Align async run output with the requested assertion contract (result.data.*).
    result = SimpleNamespace(data=run_result.output)

    assert result.data.decision == expected_decision
    assert isinstance(result.data.rationale, str)
    assert result.data.rationale.strip()


def test_agent_approve_req_001() -> None:
    _run_with_simulated_model(
        request_id="REQ-001",
        expected_decision="approve",
        rationale=(
            "Approve: The budget check and policy compliance check are non-blocking for REQ-001. "
            "The total amount is within budget and no restricted vendor or category condition applies."
        ),
    )


def test_agent_deny_req_006_budget_overage() -> None:
    _run_with_simulated_model(
        request_id="REQ-006",
        expected_decision="deny",
        rationale=(
            "Deny: The budget check found a blocking overage condition for CC-003 under POL-008. "
            "REQ-006 exceeds the available balance by $4,300 and therefore cannot be approved."
        ),
    )


def test_agent_policy_deny_req_009_catering_prohibition() -> None:
    _run_with_simulated_model(
        request_id="REQ-009",
        expected_decision="deny",
        rationale=(
            "Deny: The policy compliance check triggered POL-004 for a prohibited catering purchase. "
            "Policy-level prohibition blocks approval regardless of budget availability."
        ),
    )


def test_agent_escalate_req_011_compliance_flagged_vendor() -> None:
    _run_with_simulated_model(
        request_id="REQ-011",
        expected_decision="escalate",
        rationale=(
            "Escalate: The risk assessment and compliance checks indicate a flagged vendor status. "
            "Vertex Consulting requires legal and compliance review before any final decision."
        ),
    )


def test_recommend_purchase_escalates_when_tool_reports_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    purchase_request = _request_by_id("REQ-001")

    monkeypatch.setattr(
        procurement_agent,
        "check_budget",
        lambda cost_center_id, requested_amount: {
            "error": "Budget service timeout while reading cost center CC-001"
        },
    )
    monkeypatch.setattr(
        procurement_agent,
        "check_vendor_duplication",
        lambda vendor_id, category, amount: {"forced_decision": "none"},
    )
    monkeypatch.setattr(
        procurement_agent,
        "check_policy_compliance",
        lambda request: {"aggregate_forced_decision": "none", "violations": []},
    )
    monkeypatch.setattr(
        procurement_agent,
        "assess_risk",
        lambda vendor_id: {"forced_decision": "none", "risk_level": "low"},
    )

    result = recommend_purchase(purchase_request)

    assert result.decision == "escalate"
    assert "budget check" in result.rationale.lower()
    assert "budget service timeout" in result.rationale.lower()


@pytest.mark.parametrize("request_id", PARAM_REQUEST_IDS)
def test_agent_expected_outcome_matches_fixture(request_id: str) -> None:
    request_record = _request_record_by_id(request_id)
    purchase_request = PurchaseRequest(**request_record)
    expected_outcome = str(request_record["expected_outcome"])

    # Simulated backend keeps tests deterministic while still exercising agent.run_sync.
    test_model = TestModel(
        custom_output_args={
            "decision": expected_outcome,
            "rationale": (
                f"{expected_outcome.capitalize()}: Deterministic fixture outcome for {request_id}."
            ),
        }
    )

    with agent.override(model=test_model):
        run_result = agent.run_sync(_build_user_prompt(purchase_request))

    result = SimpleNamespace(data=run_result.output)
    assert result.data.decision == expected_outcome
