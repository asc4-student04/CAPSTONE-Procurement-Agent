# Capability: Procurement Agent

## ADDED Requirements

### Requirement: Agent Input and Output Type Contract
The system SHALL define the procurement agent in `agent.py` to accept a validated
`PurchaseRequest` input and return a validated `ProcurementRecommendation` output,
using the canonical model types defined in `models.py`.

#### Scenario: Accept valid `PurchaseRequest` and emit valid recommendation
- GIVEN a payload that validates as `PurchaseRequest`
- WHEN the procurement agent processes the request
- THEN the resulting output validates as `ProcurementRecommendation`

#### Scenario: Preserve recommendation decision enum contract
- GIVEN any successful agent run
- WHEN output is validated
- THEN `decision` is one of `approve`, `deny`, or `escalate`

#### Scenario: Preserve non-empty rationale contract
- GIVEN any successful agent run
- WHEN output is validated
- THEN `rationale` is non-empty after whitespace trimming

### Requirement: Mandatory Four-Tool Evaluation
The agent SHALL invoke all four procurement checks during each recommendation flow:
`check_budget`, `check_vendor_duplication`, `check_policy_compliance`, and `assess_risk`.

#### Scenario: All tools are called for a valid request
- GIVEN a valid `PurchaseRequest`
- WHEN the recommendation flow executes
- THEN each of the four tools is called exactly once
- AND each tool result is considered in final decision synthesis

### Requirement: Deterministic Decision Priority
When multiple checks produce different outcomes, the agent SHALL resolve the final
decision using deterministic priority order: `escalate` > `deny` > `approve`.

#### Scenario: Escalate overrides all lower-priority outcomes
- GIVEN at least one escalate-level signal from any tool
- WHEN final decision is synthesized
- THEN decision is `escalate`

#### Scenario: Deny applies when no escalation exists
- GIVEN no escalate-level signals and one or more deny-level signals
- WHEN final decision is synthesized
- THEN decision is `deny`

#### Scenario: Approve applies only when no blockers exist
- GIVEN no escalate-level or deny-level signals
- WHEN final decision is synthesized
- THEN decision is `approve`

### Requirement: Tool Error Handling and Transparency
The agent SHALL handle tool failures safely, continue with available evidence, and
surface failures in the recommendation rationale.

#### Scenario: A tool raises an exception
- GIVEN one tool throws an exception during execution
- WHEN the agent handles the request
- THEN the agent does not crash
- AND remaining tools are still evaluated where possible
- AND the final decision is `escalate`
- AND rationale includes the failed tool name and a concise error summary

#### Scenario: A tool returns an in-band error payload
- GIVEN a tool result that includes an explicit error indicator
- WHEN outcomes are synthesized
- THEN the error is treated as an escalation-level signal
- AND the final rationale records the failure context

### Requirement: System Prompt Constraints
The agent SHALL use a system prompt that enforces procurement-policy behavior,
structured-output discipline, and deterministic orchestration constraints.

#### Scenario: Prompt requires structured output only
- GIVEN the agent system prompt
- WHEN the model generates output
- THEN prompt instructions require output conforming to `ProcurementRecommendation`
- AND disallow free-form responses outside the output contract

#### Scenario: Prompt requires mandatory tool usage
- GIVEN the agent system prompt
- WHEN a valid request is processed
- THEN prompt instructions require invoking all four tools before final synthesis

#### Scenario: Prompt requires deterministic policy-aware synthesis
- GIVEN the agent system prompt
- WHEN conflicting tool outcomes occur
- THEN prompt instructions require priority order `escalate` > `deny` > `approve`
- AND require rationale to cite decision-driving factors

#### Scenario: Prompt requires failure-safe behavior
- GIVEN the agent system prompt
- WHEN a tool failure occurs
- THEN prompt instructions require non-crashing behavior, escalation fallback,
  and explicit failure mention in rationale
