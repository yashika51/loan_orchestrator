from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict
from pydantic import BaseModel, Field


class StepContext(BaseModel):
    applicant_name: str
    amount: float
    monthly_income: float
    declared_debts: float
    country: str
    loan_purpose: str | None = None
    state: Dict[str, Any] = Field(default_factory=dict)


class Step(ABC):
    def __init__(self, name: str, params: Dict[str, Any] | None = None) -> None:
        self.name = name
        self.params = params or {}

    @abstractmethod
    def run(self, ctx: StepContext) -> dict:
        """Return {'passed': bool, 'details': dict}"""
        raise NotImplementedError
