"""Main procurement agent definition and execution entry points."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from pydantic_ai import Agent

from models import ProcurementRecommendation, PurchaseRequest
from tools.budget import check_budget
from tools.policy_compliance import check_policy_compliance
from tools.risk_assessment import assess_risk
from tools.vendor_duplication import check_vendor_duplication

load_dotenv()

MODEL_NAME = os.getenv("PROCUREMENT_AGENT_MODEL", "openai:gpt-5.4-mini")

SYSTEM_PROMPT = """
You are the Procurement Intelligence Agent for purchase pre-screening.

Output Contract:
- Return ONLY a ProcurementRecommendation-compatible response.
- decision must be exactly one of: approve, deny, escalate.
- rationale must be non-empty and specific.

Mandatory Tool Execution:
- You MUST call all four tools exactly once for each valid request.
- Tools:
  1) check_budget(cost_center_id, total_amount)
  2) check_vendor_duplication(vendor_id, category, total_amount)
  3) check_policy_compliance(purchase_request)
  4) assess_risk(vendor_id)

Decision Priority (deterministic):
- escalate overrides deny and approve.
- deny overrides approve when no escalation signal exists.
- approve is allowed only when no escalate/deny signal exists.

Signal Mapping:
- Escalate if any tool reports an error/exception.
- Escalate if any tool result is escalation-level.
- Deny if no escalation exists and one or more deny-level outcomes are present.
- Approve only if all checks return non-blocking outcomes.
- If any tool returns an `error` field, you MUST mention that error in the rationale
    and set decision to `escalate`.

Rationale Rules:
- Follow this rationale template exactly using complete sentences only:
    Sentence 1: State the final decision and the specific decision-driving check(s)
    by name (budget check, vendor duplication check, policy compliance check,
    risk assessment) and cite policy IDs when applicable.
    Sentence 2: Provide key supporting evidence including relevant amounts,
    vendor names, contract status, overage, and/or threshold values.
    Sentence 3: Summarize the remaining checks and whether they were blocking
    or non-blocking.
    Optional Sentence 4: Add only if needed to explain uncertainty or error
    handling; if any tool returned an error, quote the error context and confirm
    escalation.
- Rationale length MUST be 2 to 4 complete sentences.
- Do NOT use bullet points, numbered lists, or fragments in rationale.
- Never return an empty or generic rationale.
""".strip()

agent: Agent[None, ProcurementRecommendation] = Agent(
    model=MODEL_NAME,
    output_type=ProcurementRecommendation,
    system_prompt=SYSTEM_PROMPT,
    tools=[
        check_budget,
        check_vendor_duplication,
        check_policy_compliance,
        assess_risk,
    ],
)


def _collect_tool_errors(purchase_request: PurchaseRequest) -> list[str]:
    """Run all tools once and collect surfaced error messages."""
    checks: list[tuple[str, dict[str, object]]] = []

    try:
        checks.append(
            (
                "budget check",
                check_budget(purchase_request.cost_center_id, purchase_request.total_amount),
            )
        )
    except Exception as exc:
        checks.append(("budget check", {"error": f"unexpected exception: {exc}"}))

    try:
        checks.append(
            (
                "vendor duplication check",
                check_vendor_duplication(
                    purchase_request.vendor_id,
                    purchase_request.category,
                    purchase_request.total_amount,
                ),
            )
        )
    except Exception as exc:
        checks.append(("vendor duplication check", {"error": f"unexpected exception: {exc}"}))

    try:
        checks.append(("policy compliance check", check_policy_compliance(purchase_request)))
    except Exception as exc:
        checks.append(("policy compliance check", {"error": f"unexpected exception: {exc}"}))

    try:
        checks.append(("risk assessment", assess_risk(purchase_request.vendor_id)))
    except Exception as exc:
        checks.append(("risk assessment", {"error": f"unexpected exception: {exc}"}))

    errors: list[str] = []
    for check_name, check_result in checks:
        error_message = check_result.get("error") if isinstance(check_result, dict) else None
        if isinstance(error_message, str) and error_message.strip():
            errors.append(f"{check_name}: {error_message}")

    return errors


def _build_error_escalation_recommendation(error_messages: list[str]) -> ProcurementRecommendation:
    """Create a deterministic escalation recommendation when any tool reports an error."""
    joined_errors = "; ".join(error_messages)
    rationale = (
        "Escalate: One or more mandatory procurement checks returned an error, so manual review "
        "is required before approval or denial. "
        f"Error details: {joined_errors}."
    )
    return ProcurementRecommendation(decision="escalate", rationale=rationale)


def _build_user_prompt(purchase_request: PurchaseRequest) -> str:
    """Create a deterministic prompt payload from a validated purchase request."""
    request_json = purchase_request.model_dump_json(indent=2)
    return (
        "Evaluate this purchase request using all four tools and return a "
        "ProcurementRecommendation.\n"
        f"PurchaseRequest JSON:\n{request_json}"
    )


def recommend_purchase(purchase_request: PurchaseRequest) -> ProcurementRecommendation:
    """Run the procurement agent for a validated purchase request."""
    tool_errors = _collect_tool_errors(purchase_request)
    if tool_errors:
        return _build_error_escalation_recommendation(tool_errors)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to your environment or .env file."
        )

    result = agent.run_sync(_build_user_prompt(purchase_request))
    if hasattr(result, "output"):
        return result.output
    return result.data
