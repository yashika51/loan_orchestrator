from __future__ import annotations
from typing import List
from pydantic import BaseModel
from app.schemas.enums import FinalStatus
from .step import StepResult


class RunCreate(BaseModel):
    application_id: str
    pipeline_id: str


class Run(BaseModel):
    id: str
    application_id: str
    pipeline_id: str
    step_results: List[StepResult]
    final_status: FinalStatus
