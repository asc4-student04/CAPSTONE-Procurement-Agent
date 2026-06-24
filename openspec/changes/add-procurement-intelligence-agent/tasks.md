# Tasks: add-procurement-intelligence-agent

## 1. Models and Contracts
- [x] Create `models.py` with Pydantic v2 `PurchaseRequest` and `ProcurementRecommendation`
- [x] Constrain `ProcurementRecommendation.decision` to `approve`, `deny`, or `escalate`
- [x] Enforce non-empty rationale in output model validation

## 2. Data Access Layer
- [x] Implement `data/loader.py` helpers for budgets, vendors, policies, and requests
- [x] Ensure all tool data access flows through loader functions
- [x] Confirm no tool or agent code reads files under `mock_data/` directly

## 3. Tool Implementations
- [x] Implement `tools/budget.py` with `check_budget`
- [x] Implement `tools/vendor_duplication.py` with `check_vendor_duplication`
- [x] Implement `tools/policy_compliance.py` with `check_policy_compliance`
- [x] Implement `tools/risk_assessment.py` with `assess_risk`
- [x] Add clear docstrings for all public tool functions

## 4. Agent Orchestration
- [x] Implement `agent.py` using `pydantic_ai.Agent(..., output_type=ProcurementRecommendation)`
- [x] Register and call all four tools for every recommendation flow
- [x] Apply final decision priority `escalate > deny > approve`
- [x] Catch tool errors and include failure details in rationale

## 5. Tests
- [x] Add tests for each tool success path under `tests/`
- [x] Add agent tests covering approve, deny, and escalate scenarios
- [ ] Add tests validating non-empty rationale and constrained decision values
- [x] Add a partial-data or tool-failure scenario that escalates with error rationale

## 6. Verification
- [x] Run `openspec validate add-procurement-intelligence-agent`
- [ ] Run `pytest tests/ -v --tb=short --junitxml=docs/test-results.xml`
- [ ] Update Go/No-Go evidence with test and validation outcomes as needed
