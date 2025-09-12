from __future__ import annotations
from typing import Dict, Any, Optional
from .base import Step, StepContext


# -------------------------------
# Step: Debt-to-Income Rule
# -------------------------------
class DtiRule(Step):
    def run(self, ctx: StepContext) -> dict:
        max_dti = float(self.params.get("max_dti", 0.40))
        income = float(ctx.monthly_income or 0.0)

        if income <= 0.0:
            ctx.state["dti"] = None
            return {
                "passed": False,
                "details": {
                    "reason": "non_positive_income",
                    "monthly_income": ctx.monthly_income,
                    "declared_debts": ctx.declared_debts,
                    "dti": None,
                    "max_dti": max_dti,
                },
            }

        dti = float(ctx.declared_debts or 0.0) / income
        ctx.state["dti"] = dti
        return {"passed": dti < max_dti, "details": {"dti": dti, "max_dti": max_dti}}


# -------------------------------
# Step: Amount Policy
# -------------------------------
DEFAULT_CAPS: Dict[str, float] = {
    "ES": 30000,
    "FR": 25000,
    "DE": 35000,
    "OTHER": 20000,
}


class AmountPolicy(Step):
    def run(self, ctx: StepContext) -> dict:
        caps = {**DEFAULT_CAPS, **self.params.get("caps", {})}
        country = (ctx.country or "").upper() or "OTHER"
        cap = float(caps.get(country, caps["OTHER"]))
        ctx.state["max_allowed"] = cap
        passed = float(ctx.amount or 0.0) <= cap
        return {"passed": passed, "details": {"cap": cap}}


# -------------------------------
# Step: Risk Scoring
# -------------------------------
class RiskScoring(Step):
    def _cap(self, ctx: StepContext) -> float:
        caps = {**DEFAULT_CAPS, **self.params.get("caps", {})}
        country = (ctx.country or "").upper() or "OTHER"
        return float(ctx.state.get("max_allowed", caps.get(country, caps["OTHER"])))

    def run(self, ctx: StepContext) -> dict:
        approve_threshold = float(self.params.get("approve_threshold", 45))
        raw_dti: float | None = ctx.state.get("dti")
        dti = float(raw_dti) if isinstance(raw_dti, (float, int)) else 1.0
        cap = self._cap(ctx)
        amount = float(ctx.amount or 0.0)  # noqa: UP038
        denom = max(cap, 1.0)
        risk = (dti * 100.0) + (amount / denom * 20.0)

        ctx.state["risk"] = risk
        details = {
            "risk": risk,
            "approve_threshold": approve_threshold,
            "dti_used": dti,
            "max_allowed_used": cap,
            "note": "dti defaulted to 1.0 due to missing/None" if raw_dti is None else None,
        }
        return {"passed": risk <= approve_threshold, "details": details}


# -------------------------------
# Step: Sentiment Check
# -------------------------------
# -------------------------------
# Step: Sentiment Check
# -------------------------------
class SentimentCheck(Step):
    """
    Decision order
      1) Try Hugging Face zero-shot (open-source, local) with default model.
      2) Else fall back to keywords only.

    Returns:
      {"passed": bool, "details": {"flagged": bool, "model_reason": str, ...}}
    """

    DEFAULT_KEYWORDS = ["gambling", "crypto", "speculative", "betting", "casino"]  # noqa: RUF012

    # cache for HF pipelines so they load once per process
    _HF_PIPELINE = None
    _HF_MODEL_NAME = "valhalla/distilbart-mnli-12-1"  # fast CPU-friendly MNLI

    def _try_openai_model(self):
        """ Placeholder for future OpenAI integration """
        pass

    def _try_hf_zero_shot(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Attempt zero-shot classification using transformers.
        Returns a dict with {"flagged": bool, "reason": str, "scores": {...}} on success,
        or None if HF not available / errors.
        """
        if not text:
            # keep it consistent; we'll map to no_reason_given in run()
            return {"flagged": False, "reason": "empty_text", "scores": {}}

        try:
            from transformers import pipeline  # type: ignore
        except Exception:
            return None  # transformers not installed

        try:
            if self._HF_PIPELINE is None:
                # device: -1 = CPU. If later add GPU, change to 0.
                self._HF_PIPELINE = pipeline(
                    "zero-shot-classification",
                    model=self._HF_MODEL_NAME,
                    device=-1,
                )

            clf = self._HF_PIPELINE
            labels = ["risky", "illegal", "speculative", "safe"]
            out = clf(
                text,
                labels,
                hypothesis_template="This loan purpose is {}.",
                multi_label=True,
            )
            scores = {lbl: float(scr) for lbl, scr in zip(out["labels"], out["scores"])}

            # simple policy: flag if illegal>=0.60 or max(risky,speculative)>=0.60
            risky_score = max(scores.get("risky", 0.0), scores.get("speculative", 0.0))
            illegal_score = scores.get("illegal", 0.0)
            safe_score = scores.get("safe", 0.0)

            threshold = 0.60
            flagged = (illegal_score >= threshold) or (risky_score >= threshold)

            if (
                not flagged and safe_score >= 0.70 and max(risky_score, illegal_score) <= 0.40
            ):  # noqa: PLR2004
                reason = "safe_high_confidence"
            else:
                reason = (
                    "illegal"
                    if illegal_score >= threshold
                    else ("risky/speculative" if risky_score >= threshold else "below_threshold")
                )

            return {
                "flagged": bool(flagged),
                "reason": reason,
                "scores": scores,
                "model": self._HF_MODEL_NAME,
            }
        except Exception:
            return None  # any HF/runtime error → fallback chain

    def run(self, ctx: StepContext) -> dict:
        text = (ctx.loan_purpose or "").strip()

        # 0) No purpose at all
        if not text:
            return {
                "passed": True,
                "details": {
                    "flagged": False,
                    "model_reason": "no_reason_given",
                    "scores": {},
                    "model": None,
                },
            }

        low = text.lower()
        keywords = [kw.lower() for kw in self.params.get("risky_keywords", self.DEFAULT_KEYWORDS)]
        kw_flag = any(kw in low for kw in keywords)

        # 1) Try HF zero-shot (no config required)
        hf = self._try_hf_zero_shot(text)
        if hf is not None:
            flagged = bool(hf.get("flagged", False) or kw_flag)  # keep keywords as a weak prior
            hf_reason = hf.get("reason")

            # Map “no meaningful reason” to no_reason_given
            if (
                not flagged
                and not kw_flag
                and (hf_reason is None or hf_reason in {"below_threshold", "empty_text"})
            ):
                model_reason = "no_reason_given"
            else:
                model_reason = hf_reason or ("keyword_match" if kw_flag else "no_reason_given")

            details = {
                "flagged": flagged,
                "model_reason": model_reason,
                "scores": hf.get("scores") or {},
                "model": hf.get("model"),
            }
            return {"passed": not flagged, "details": details}

        # 2) Final fallback: keywords only (no HF)
        flagged = kw_flag
        model_reason = "keyword_match" if kw_flag else "no_reason_given"
        return {
            "passed": not flagged,
            "details": {
                "flagged": bool(flagged),
                "model_reason": model_reason,
                "scores": {},
                "model": None,
            },
        }


# -------------------------------
# Registry
# -------------------------------
STEP_REGISTRY: Dict[str, type[Step]] = {
    "dti_rule": DtiRule,
    "amount_policy": AmountPolicy,
    "risk_scoring": RiskScoring,
    "sentiment_check": SentimentCheck,
}
