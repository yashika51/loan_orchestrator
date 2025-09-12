from app.steps.base import StepContext
from app.steps.catalog import DtiRule, AmountPolicy, RiskScoring, SentimentCheck


def make_ctx(**overrides):
    base = dict(
        applicant_name="Tester",
        amount=10000.0,
        monthly_income=4000.0,
        declared_debts=500.0,
        country="ES",
        loan_purpose="buy a family car",
        state={},
    )
    base.update(overrides)
    return StepContext(**base)


def test_dti_rule_pass():
    ctx = make_ctx()
    out = DtiRule("dti_rule").run(ctx)
    assert out["passed"] is True
    assert "dti" in out["details"]


def test_amount_policy_cap():
    ctx = make_ctx(country="FR")
    out = AmountPolicy("amount_policy").run(ctx)
    assert out["passed"] is True
    assert out["details"]["cap"] == 25000  # noqa: PLR2004


def test_risk_scoring_threshold():
    ctx = make_ctx()
    DtiRule("dti_rule").run(ctx)
    AmountPolicy("amount_policy").run(ctx)
    out = RiskScoring("risk_scoring").run(ctx)
    assert "risk" in out["details"]
    assert isinstance(out["passed"], bool)


def test_sentiment_keywords_flagged():
    ctx = make_ctx(loan_purpose="open a crypto casino")
    out = SentimentCheck("sentiment_check").run(ctx)
    assert out["details"]["flagged"] is True
