from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class PurchaseRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    request_id: str
    requestor: str
    cost_center_id: str
    vendor_name: str
    vendor_id: str
    category: str
    item_description: str
    quantity: int
    unit_price: float
    total_amount: float


class ProcurementRecommendation(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    decision: Literal["approve", "deny", "escalate"]
    rationale: str

    @field_validator("rationale")
    @classmethod
    def validate_rationale(cls, value: str) -> str:
        if not value:
            raise ValueError("rationale must be non-empty")
        return value
