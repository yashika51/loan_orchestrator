from typing import Any, Dict, Literal
from pydantic import BaseModel, Field
from app.schemas.enums import FinalStatus

RuleKind = Literal["any_failed", "flag_equals", "score_le", "greater_than"]


class TerminalRule(BaseModel):
    kind: RuleKind
    config: Dict[str, Any] = Field(default_factory=dict)
    status: FinalStatus
