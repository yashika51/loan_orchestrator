from __future__ import annotations
from typing import Optional, Dict, Any
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.enums import FinalStatus

client = TestClient(app)


def _get_or_create_default_pipeline_id() -> str:
    # Try to find the seeded "default" pipeline (startup seeds it)
    r = client.get("/pipelines")
    assert r.status_code == 200  # noqa: PLR2004
    items = r.json()["items"]
    for p in items:
        if p["name"] == "default":
            return p["id"]

    # Fallback: create it if for some reason it wasn't seeded
    payload = {
        "name": "default",
        "steps": [
            {"name": "dti_rule", "params": {"max_dti": 0.40}},
            {
                "name": "amount_policy",
                "params": {"caps": {"ES": 30000, "FR": 25000, "DE": 35000, "OTHER": 20000}},
            },
            {"name": "sentiment_check", "params": {}},
            {"name": "risk_scoring", "params": {"approve_threshold": 45}},
        ],
        "terminal_rules": [
            {
                "kind": "any_failed",
                "config": {"steps": ["dti_rule", "amount_policy"]},
                "status": "REJECTED",
            },
            {
                "kind": "flag_equals",
                "config": {"step": "sentiment_check", "key": "flagged", "equals": True},
                "status": "REJECTED",
            },
            {
                "kind": "score_le",
                "config": {"step": "risk_scoring", "field": "risk", "threshold": 45},
                "status": "APPROVED",
            },
        ],
    }
    r = client.post("/pipelines", json=payload)
    assert r.status_code in (200, 409), r.text
    if r.status_code == 200:  # noqa: PLR2004
        return r.json()["id"]
    # If 409, fetch the id again
    r = client.get("/pipelines")
    items = r.json()["items"]
    for p in items:
        if p["name"] == "default":
            return p["id"]
    raise AssertionError("Could not obtain default pipeline id")


def _create_application(payload: Dict[str, Any]) -> str:
    r = client.post("/applications", json=payload)
    assert r.status_code == 200, r.text  # noqa: PLR2004
    return r.json()["id"]


def _run(pipeline_id: str, application_id: str) -> Dict[str, Any]:
    r = client.post("/runs", json={"pipeline_id": pipeline_id, "application_id": application_id})
    assert r.status_code == 200, r.text  # noqa: PLR2004
    return r.json()


def test_api_integration_real_outcomes():
    pipe_id = _get_or_create_default_pipeline_id()

    # Case 1: Eva → sentiment keyword "gambling" → REJECTED
    eva_app_id = _create_application(
        {
            "applicant_name": "Eva",
            "amount": 15000,
            "monthly_income": 5000,
            "declared_debts": 200,
            "country": "ES",
            "loan_purpose": "purpose: gambling",  # deterministic reject through keyword
        }
    )
    eva_run = _run(pipe_id, eva_app_id)
    assert eva_run["final_status"] == FinalStatus.REJECTED.value
    assert len(eva_run["step_results"]) == 4  # noqa: PLR2004

    # Case 2: Mia → risk 46 (>45) → NEEDS_REVIEW
    #   dti = 900/3000 = 0.30 (pass), cap FR=25k (pass),
    #   risk = 30 + (20000/25000)*20 = 46
    mia_app_id = _create_application(
        {
            "applicant_name": "Mia",
            "amount": 20000,
            "monthly_income": 3000,
            "declared_debts": 900,
            "country": "FR",
            "loan_purpose": "home improvement",
        }
    )
    mia_run = _run(pipe_id, mia_app_id)
    assert mia_run["final_status"] == FinalStatus.NEEDS_REVIEW.value
    assert len(mia_run["step_results"]) == 4  # noqa: PLR2004

    # Case 3: Alex → low risk → APPROVED
    #   dti = 200/6000 ≈ 0.0333, cap DE=35k, risk ≈ 9.04 <= 45
    alex_app_id = _create_application(
        {
            "applicant_name": "Alex",
            "amount": 10000,
            "monthly_income": 6000,
            "declared_debts": 200,
            "country": "DE",
            "loan_purpose": "buy a family car",
        }
    )
    alex_run = _run(pipe_id, alex_app_id)
    assert alex_run["final_status"] == FinalStatus.APPROVED.value
    assert len(alex_run["step_results"]) == 4  # noqa: PLR2004


def test_api_integration_dti_failure_rejects():
    pipe_id = _get_or_create_default_pipeline_id()
    zero_app_id = _create_application(
        {
            "applicant_name": "ZeroIncome",
            "amount": 5000,
            "monthly_income": 0,  # DTI invalid → explicit fail
            "declared_debts": 100,
            "country": "ES",
            "loan_purpose": "buy food",
        }
    )
    run = _run(pipe_id, zero_app_id)
    assert run["final_status"] == FinalStatus.REJECTED.value
    assert len(run["step_results"]) == 4  # noqa: PLR2004
