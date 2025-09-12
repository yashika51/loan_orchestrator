from __future__ import annotations
from typing import List, Dict, Any, Tuple
from fastapi import HTTPException
from app.schemas.enums import FinalStatus
from ..schemas import PipelineCreate, StepDefinition, TerminalRule
from ..steps.specs import STEP_NAMES, STEP_OUTPUT_FIELDS, STEP_NUMERIC_FIELDS

SUPPORTED_RULE_KINDS = {"any_failed", "score_le", "flag_equals", "greater_than"}


class PipelineValidator:
    @staticmethod
    def _validate_steps(steps: List[StepDefinition]) -> Tuple[set[str], list[str]]:
        errors: list[str] = []
        if not steps:
            errors.append("Pipeline must contain at least one step.")

        names = [s.name for s in steps]
        for s in steps:
            if s.name not in STEP_NAMES:
                errors.append(f"Unknown step: '{s.name}'. Valid: {sorted(STEP_NAMES)}")

        # enforce unique names to avoid rule-matching collisions
        duplicates = {n for n in names if names.count(n) > 1}
        if duplicates:
            errors.append(f"Duplicate step names not allowed: {sorted(duplicates)}")

        return set(names), errors

    @staticmethod
    def _require_keys(cfg: Dict[str, Any], required: list[str], ctx: str, errors: list[str]):
        for k in required:
            if k not in cfg:
                errors.append(f"{ctx}: missing required key '{k}'")

    @staticmethod
    def _coerce_status(val: Any) -> str | None:
        try:
            return FinalStatus(val).value
        except Exception:
            return None

    @staticmethod
    def _validate_rules(rules: List[TerminalRule], step_names: set[str]) -> list[str]:
        errors: list[str] = []
        if not rules:
            errors.append("Pipeline must define at least one terminal rule.")

        for idx, rule in enumerate(rules):
            ctx = f"rule[{idx}] kind={rule.kind}"
            if rule.kind not in SUPPORTED_RULE_KINDS:
                errors.append(
                    f"{ctx}: unsupported kind '{rule.kind}'. Valid: {sorted(SUPPORTED_RULE_KINDS)}"
                )
                continue

            cfg = rule.config or {}

            status_value = PipelineValidator._coerce_status(rule.status)
            if status_value is None:
                errors.append(
                    f"{ctx}: invalid status '{rule.status}'. Allowed: {[s for s in FinalStatus]}"
                )

            if rule.kind == "any_failed":
                PipelineValidator._require_keys(cfg, ["steps"], ctx, errors)
                steps = cfg.get("steps", [])
                if not isinstance(steps, list) or not all(isinstance(x, str) for x in steps):
                    errors.append(f"{ctx}: 'steps' must be a list of step names")
                else:
                    unknown = [x for x in steps if x not in step_names]
                    if unknown:
                        errors.append(f"{ctx}: unknown steps: {unknown}")

            elif rule.kind in ("score_le", "greater_than"):
                PipelineValidator._require_keys(cfg, ["step", "field", "threshold"], ctx, errors)
                step, field, thr = cfg.get("step"), cfg.get("field"), cfg.get("threshold")
                if step not in step_names:
                    errors.append(f"{ctx}: step '{step}' not found in pipeline")
                if not isinstance(field, str):
                    errors.append(f"{ctx}: 'field' must be a string")
                if not isinstance(thr, (int, float)):  # noqa: UP038
                    errors.append(f"{ctx}: 'threshold' must be numeric")
                numeric = STEP_NUMERIC_FIELDS.get(step, set())
                if numeric and isinstance(field, str) and field not in numeric:
                    errors.append(
                        f"{ctx}: '{field}' is not a numeric output of step '{step}'. Known: {sorted(numeric)}"
                    )

            elif rule.kind == "flag_equals":
                PipelineValidator._require_keys(cfg, ["step", "key", "equals"], ctx, errors)
                step, key = cfg.get("step"), cfg.get("key")
                if step not in step_names:
                    errors.append(f"{ctx}: step '{step}' not found in pipeline")
                if not isinstance(key, str):
                    errors.append(f"{ctx}: 'key' must be a string")
                known = STEP_OUTPUT_FIELDS.get(step, set())
                if known and isinstance(key, str) and key not in known:
                    errors.append(
                        f"{ctx}: key '{key}' not in details of step '{step}'. Known: {sorted(known)}"
                    )

        return errors

    @staticmethod
    def validate_pipeline(payload: PipelineCreate) -> None:
        names, step_errors = PipelineValidator._validate_steps(payload.steps)
        rule_errors = PipelineValidator._validate_rules(payload.terminal_rules, names)
        errors = step_errors + rule_errors
        if errors:
            raise HTTPException(status_code=422, detail={"errors": errors})
