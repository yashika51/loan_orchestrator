from __future__ import annotations
from typing import List
from pydantic import BaseModel
from .step import StepDefinition
from .rule import TerminalRule


class PipelineCreate(BaseModel):
    name: str
    steps: List[StepDefinition]
    terminal_rules: List[TerminalRule]


class Pipeline(PipelineCreate):
    id: str
