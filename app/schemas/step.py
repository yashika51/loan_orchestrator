from __future__ import annotations
from typing import Any, Dict
from pydantic import BaseModel, Field


class StepDefinition(BaseModel):
    name: str
    params: Dict[str, Any] = Field(default_factory=dict)


class StepResult(BaseModel):
    step_name: str
    passed: bool | None
    details: Dict[str, Any] = Field(default_factory=dict)
