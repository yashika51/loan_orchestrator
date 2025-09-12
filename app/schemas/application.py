from __future__ import annotations
from pydantic import BaseModel, Field


class LoanApplicationCreate(BaseModel):
    applicant_name: str
    amount: float = Field(ge=0)
    monthly_income: float = Field(ge=0)
    declared_debts: float = Field(ge=0)
    country: str
    loan_purpose: str | None = None


class LoanApplication(LoanApplicationCreate):
    id: str
