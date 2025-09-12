from app.services.orchestrator import Orchestrator
from app.schemas import StepDefinition, TerminalRule
from app.schemas.enums import FinalStatus
from app.steps.base import StepContext
import pytest

STEPS = [
    StepDefinition(name="dti_rule", params={"max_dti": 0.40}),
    StepDefinition(name="amount_policy", params={}),
    StepDefinition(name="sentiment_check", params={}),
    StepDefinition(name="risk_scoring", params={"approve_threshold": 45}),
]
RULES = [
    TerminalRule(
        kind="any_failed",
        config={"steps": ["dti_rule", "amount_policy"]},
        status=FinalStatus.REJECTED,
    ),
    TerminalRule(
        kind="flag_equals",
        config={"step": "sentiment_check", "key": "flagged", "equals": True},
        status=FinalStatus.REJECTED,
    ),
    TerminalRule(
        kind="score_le",
        config={"step": "risk_scoring", "field": "risk", "threshold": 45},
        status=FinalStatus.APPROVED,
    ),
    # fallback to NEEDS_REVIEW in orchestrator if nothing matches
]


def run_case(
    name: str,
    amount: float,
    monthly_income: float,
    declared_debts: float,
    country: str,
    purpose: str | None,
):
    ctx = StepContext(
        applicant_name=name,
        amount=amount,
        monthly_income=monthly_income,
        declared_debts=declared_debts,
        country=country,
        loan_purpose=purpose,
        state={},
    )
    return Orchestrator().execute(STEPS, RULES, ctx)


@pytest.mark.parametrize(
    "params,expected",
    [
        # Eva: sentiment should hard-reject (keyword "gambling")
        (
            {
                "name": "Eva",
                "amount": 15000,
                "monthly_income": 5000,
                "declared_debts": 200,
                "country": "ES",
                "purpose": "purpose: gambling",
            },
            FinalStatus.REJECTED,
        ),
        # Mia: passes DTI & cap, but risk = 46 (>45) => NEEDS_REVIEW
        (
            {
                "name": "Mia",
                "amount": 20000,
                "monthly_income": 3000,
                "declared_debts": 900,
                "country": "FR",
                "purpose": "home improvement",
            },
            FinalStatus.NEEDS_REVIEW,
        ),
        # Alex: safe metrics => APPROVED
        (
            {
                "name": "Alex",
                "amount": 10000,
                "monthly_income": 6000,
                "declared_debts": 200,
                "country": "DE",
                "purpose": "buy a family car",
            },
            FinalStatus.APPROVED,
        ),
    ],
)
def test_orchestrator_real_outcomes(params, expected):
    results, final = run_case(**params)
    # sanity: we always run 4 steps
    assert len(results) == 4  # noqa: PLR2004
    assert final == expected


def test_dti_fail_rejects():
    # Income = 0 => DTI step fails explicitly -> Reject via any_failed rule
    results, final = run_case("ZeroIncome", 5000, 0, 100, "ES", "buy food")
    assert len(results) == 4  # noqa: PLR2004
    assert final == FinalStatus.REJECTED
    # confirm DTI step passed=False in logs
    dti = next(r for r in results if r.step_name == "dti_rule")
    assert dti.passed is False
