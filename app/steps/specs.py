# Which steps exist (keep in sync with STEP_REGISTRY names)
STEP_NAMES = {
    "dti_rule",
    "amount_policy",
    "risk_scoring",
    "sentiment_check",
}

# Minimal output schema for validation: keys each step places in StepResult.details
# Note: Some keys can be optional depending on execution path (e.g., note, scores).
STEP_OUTPUT_FIELDS = {
    "dti_rule": {"dti", "max_dti"},
    "amount_policy": {"cap"},
    "risk_scoring": {"risk", "approve_threshold", "dti_used", "max_allowed_used", "note"},
    # Sentiment now exposes scores (per-label probabilities) and model (e.g., HF model id)
    "sentiment_check": {"flagged", "model_reason", "scores", "model"},
}

# Canonical numeric fields per step (used by numeric comparators in terminal rules)
STEP_NUMERIC_FIELDS = {
    "dti_rule": {"dti", "max_dti"},
    "amount_policy": {"cap"},
    "risk_scoring": {"risk"},
}

# Default params (helpful for UI forms; not enforced here)
STEP_PARAM_DEFAULTS = {
    "dti_rule": {"max_dti": 0.40},
    "amount_policy": {"caps": {"ES": 30000, "FR": 25000, "DE": 35000, "OTHER": 20000}},
    "risk_scoring": {"approve_threshold": 45},
    "sentiment_check": {},
}
