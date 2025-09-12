from fastapi import APIRouter, HTTPException, Query
from ..schemas import RunCreate, Run
from ..utils import gen_id
from ..steps.base import StepContext
from ..services.orchestrator import Orchestrator
from ..config import settings
from ..repositories.sql import SqlRepo

router = APIRouter(prefix="/runs", tags=["runs"])

r = SqlRepo()


@router.post("", response_model=Run)
def create_run(payload: RunCreate):
    app = r.get_application(payload.application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    pipeline = r.get_pipeline(payload.pipeline_id)
    if not pipeline:
        raise HTTPException(404, "Pipeline not found")

    ctx = StepContext(**app.model_dump(), state={})

    openai_client = None
    if settings.openai_api_key:
        try:
            from openai import OpenAI

            openai_client = OpenAI(api_key=settings.openai_api_key)
        except Exception:
            openai_client = None

    orch = Orchestrator(openai_client=openai_client, openai_model=settings.openai_model)
    step_results, final = orch.execute(pipeline.steps, pipeline.terminal_rules, ctx)

    run = Run(
        id=gen_id("run"),
        application_id=app.id,
        pipeline_id=pipeline.id,
        step_results=step_results,
        final_status=final,
    )
    r.create_run(run)
    return run


@router.get("")
def list_runs(
    application_id: str | None = Query(default=None),
    pipeline_id: str | None = Query(default=None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    items, total = r.list_runs(
        application_id=application_id, pipeline_id=pipeline_id, limit=limit, offset=offset
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{run_id}", response_model=Run)
def get_run(run_id: str):
    run = r.get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run
