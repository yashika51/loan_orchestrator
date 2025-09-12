from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from fastapi import HTTPException
from app.schemas.enums import FinalStatus
from ..schemas import StepDefinition, TerminalRule, StepResult
from ..steps.catalog import STEP_REGISTRY
from ..steps.base import StepContext


class Orchestrator:
    def __init__(self, openai_client: Optional[Any] = None, openai_model: Optional[str] = None):
        self.openai_client = openai_client
        self.openai_model = openai_model

    def execute(
        self,
        steps: List[StepDefinition],
        rules: List[TerminalRule],
        ctx: StepContext,
    ) -> Tuple[List[StepResult], FinalStatus]:
        results: List[StepResult] = []

        for sd in steps:
            cls = STEP_REGISTRY.get(sd.name)
            if not cls:
                raise HTTPException(status_code=422, detail=f"Unknown step: {sd.name}")

            params = dict(sd.params or {})
            if sd.name == "sentiment_check":
                params.setdefault("openai_client", self.openai_client)
                if self.openai_model:
                    params.setdefault("openai_model", self.openai_model)

            step = cls(name=sd.name, params=params)

            try:
                out: Dict[str, Any] = step.run(ctx) or {}
                passed = bool(out.get("passed"))
                details = out.get("details", {}) or {}
            except Exception as e:
                passed = False
                details = {"error": f"step_error: {e!s}"}

            results.append(StepResult(step_name=sd.name, passed=passed, details=details))

        return results, self._apply_rules(results, rules)

    def _apply_rules(self, results: List[StepResult], rules: List[TerminalRule]) -> FinalStatus:
        by_name: Dict[str, StepResult] = {r.step_name: r for r in results}

        for rule in rules:
            cfg = rule.config or {}
            status = FinalStatus(rule.status)  # accepts enum or string

            if rule.kind == "any_failed":
                names = cfg.get("steps", [])
                if any((by_name.get(n) and not by_name[n].passed) for n in names):
                    return status

            elif rule.kind == "score_le":
                step, field, thr = cfg.get("step"), cfg.get("field"), cfg.get("threshold")
                r = by_name.get(step)
                if r and isinstance(r.details, dict):
                    val = r.details.get(field)
                    try:
                        if float(val) <= float(thr):
                            return status
                    except Exception:
                        pass

            elif rule.kind == "greater_than":
                step, field, thr = cfg.get("step"), cfg.get("field"), cfg.get("threshold")
                r = by_name.get(step)
                if r and isinstance(r.details, dict):
                    val = r.details.get(field)
                    try:
                        if float(val) > float(thr):
                            return status
                    except Exception:
                        pass

            elif rule.kind == "flag_equals":
                step, key, equals = cfg.get("step"), cfg.get("key"), cfg.get("equals")
                r = by_name.get(step)
                if r and isinstance(r.details, dict):
                    if r.details.get(key) == equals:
                        return status

        return FinalStatus.NEEDS_REVIEW
