from __future__ import annotations
from typing import List, Optional, Tuple, Union, Any
from sqlmodel import select
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from ..schemas import (
    LoanApplication,
    LoanApplicationCreate,
    Pipeline,
    PipelineCreate,
    Run,
    StepDefinition,
    StepResult,
    TerminalRule,
)
from ..orm.models import ApplicationORM, PipelineORM, RunORM
from ..utils import gen_id
from ..db import session_scope

# Returns (items, total)
Paginated = Tuple[List, int]


class SqlRepo:
    # ---------- Applications ----------
    def create_application(self, payload: LoanApplicationCreate) -> LoanApplication:
        with session_scope() as s:
            app_id = gen_id("app")
            orm = ApplicationORM(id=app_id, **payload.model_dump())
            s.add(orm)
            s.commit()
            s.refresh(orm)
            return LoanApplication(id=orm.id, **payload.model_dump())

    def get_application(self, app_id: str) -> Optional[LoanApplication]:
        with session_scope() as s:
            orm = s.get(ApplicationORM, app_id)
            if not orm:
                return None
            return LoanApplication(
                id=orm.id,
                applicant_name=orm.applicant_name,
                amount=orm.amount,
                monthly_income=orm.monthly_income,
                declared_debts=orm.declared_debts,
                country=orm.country,
                loan_purpose=orm.loan_purpose,
            )

    def list_applications(self, limit: int = 50, offset: int = 0) -> Paginated:
        with session_scope() as s:
            total = s.exec(select(func.count()).select_from(ApplicationORM)).one()
            rows = s.exec(select(ApplicationORM).offset(offset).limit(limit)).all()
            items = [
                LoanApplication(
                    id=orm.id,
                    applicant_name=orm.applicant_name,
                    amount=orm.amount,
                    monthly_income=orm.monthly_income,
                    declared_debts=orm.declared_debts,
                    country=orm.country,
                    loan_purpose=orm.loan_purpose,
                )
                for orm in rows
            ]
            return items, int(total)

    def delete_application(self, app_id: str) -> bool:
        """
        Delete an application by id.
        Returns True if deleted, False if not found.
        """
        with session_scope() as s:
            orm = s.get(ApplicationORM, app_id)
            if not orm:
                return False
            s.delete(orm)
            s.commit()
            return True

    # ---------- Pipelines ----------
    def _payload_to_parts(
        self, payload: Union[PipelineCreate, Pipeline]
    ) -> tuple[str, List[dict[str, Any]], List[dict[str, Any]]]:
        """
        Normalize PipelineCreate or Pipeline into (name, steps_json, terminal_rules_json)
        """
        data = payload.model_dump()
        name: str = data["name"]
        steps_json: List[dict] = [
            sd if isinstance(sd, dict) else dict(sd) for sd in data.get("steps", [])
        ]
        rules_json: List[dict] = [
            tr if isinstance(tr, dict) else dict(tr) for tr in data.get("terminal_rules", [])
        ]
        return name, steps_json, rules_json

    def get_pipeline_by_name(self, name: str) -> Optional[Pipeline]:
        with session_scope() as s:
            orm = s.exec(select(PipelineORM).where(PipelineORM.name == name)).first()
            if not orm:
                return None
            steps = [StepDefinition(**x) for x in (orm.steps_json or [])]
            rules = [TerminalRule(**x) for x in (orm.terminal_rules_json or [])]
            return Pipeline(id=orm.id, name=orm.name, steps=steps, terminal_rules=rules)

    def create_pipeline(self, payload: Union[PipelineCreate, Pipeline]) -> Pipeline:
        """
        Create a pipeline. Raises ValueError if name already exists.
        Accepts both PipelineCreate and Pipeline (duck-typed).
        """
        name, steps_json, rules_json = self._payload_to_parts(payload)

        with session_scope() as s:
            # pre-check uniqueness by name so we can return a clean 409 upstream
            exists = s.exec(select(PipelineORM.id).where(PipelineORM.name == name)).first()
            if exists:
                raise ValueError(f"Pipeline name '{name}' already exists")

            pid = gen_id("pipe")
            orm = PipelineORM(
                id=pid,
                name=name,
                steps_json=steps_json,
                terminal_rules_json=rules_json,
            )
            s.add(orm)
            try:
                s.commit()
            except IntegrityError as e:
                s.rollback()
                # race-safe guard (unique name)
                raise ValueError(f"Pipeline name '{name}' already exists") from e
            s.refresh(orm)

            return Pipeline(
                id=orm.id,
                name=orm.name,
                steps=[StepDefinition(**x) for x in (orm.steps_json or [])],
                terminal_rules=[TerminalRule(**x) for x in (orm.terminal_rules_json or [])],
            )

    def update_pipeline(
        self, pipeline_id: str, payload: Union[PipelineCreate, Pipeline]
    ) -> Optional[Pipeline]:
        """
        Update a pipeline by id. Returns None if not found.
        Raises ValueError if changing the name to one that exists on another pipeline.
        """
        name, steps_json, rules_json = self._payload_to_parts(payload)

        with session_scope() as s:
            orm = s.get(PipelineORM, pipeline_id)
            if not orm:
                return None

            # If renaming, check name uniqueness
            if orm.name != name:
                collision = s.exec(
                    select(PipelineORM.id).where(
                        PipelineORM.name == name, PipelineORM.id != pipeline_id
                    )
                ).first()
                if collision:
                    raise ValueError(f"Pipeline name '{name}' already exists")

            orm.name = name
            orm.steps_json = steps_json
            orm.terminal_rules_json = rules_json
            s.add(orm)
            try:
                s.commit()
            except IntegrityError as e:
                s.rollback()
                raise ValueError(f"Pipeline name '{name}' already exists") from e
            s.refresh(orm)

            return Pipeline(
                id=orm.id,
                name=orm.name,
                steps=[StepDefinition(**x) for x in (orm.steps_json or [])],
                terminal_rules=[TerminalRule(**x) for x in (orm.terminal_rules_json or [])],
            )

    def get_pipeline(self, pipeline_id: str) -> Optional[Pipeline]:
        with session_scope() as s:
            orm = s.get(PipelineORM, pipeline_id)
            if not orm:
                return None
            steps = [StepDefinition(**x) for x in orm.steps_json or []]
            rules = [TerminalRule(**x) for x in orm.terminal_rules_json or []]
            return Pipeline(id=orm.id, name=orm.name, steps=steps, terminal_rules=rules)

    def list_pipelines(self, limit: int = 50, offset: int = 0) -> Paginated:
        with session_scope() as s:
            total = s.exec(select(func.count()).select_from(PipelineORM)).one()
            rows = s.exec(select(PipelineORM).offset(offset).limit(limit)).all()
            items: List[Pipeline] = []
            for orm in rows:
                steps = [StepDefinition(**x) for x in (orm.steps_json or [])]
                rules = [TerminalRule(**x) for x in (orm.terminal_rules_json or [])]
                items.append(Pipeline(id=orm.id, name=orm.name, steps=steps, terminal_rules=rules))
            return items, int(total)

    def delete_pipeline(self, pipeline_id: str) -> bool:
        """
        Delete a pipeline by id.
        Returns True if deleted, False if not found.
        """
        with session_scope() as s:
            orm = s.get(PipelineORM, pipeline_id)
            if not orm:
                return False
            s.delete(orm)
            s.commit()
            return True

    # ---------- Runs ----------
    def create_run(self, run: Run) -> Run:
        with session_scope() as s:
            orm = RunORM(
                id=run.id,
                application_id=run.application_id,
                pipeline_id=run.pipeline_id,
                step_results_json=[sr.model_dump() for sr in run.step_results],
                final_status=(
                    run.final_status.value
                    if hasattr(run.final_status, "value")
                    else run.final_status
                ),
            )
            s.add(orm)
            s.commit()
            s.refresh(orm)
            return run

    def get_run(self, run_id: str) -> Optional[Run]:
        with session_scope() as s:
            orm = s.get(RunORM, run_id)
            if not orm:
                return None
            step_results = [StepResult(**x) for x in (orm.step_results_json or [])]
            return Run(
                id=orm.id,
                application_id=orm.application_id,
                pipeline_id=orm.pipeline_id,
                step_results=step_results,
                final_status=orm.final_status,
            )

    def list_runs(
        self,
        application_id: Optional[str] = None,
        pipeline_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Paginated:
        with session_scope() as s:
            q = select(RunORM)
            cq = select(func.count()).select_from(RunORM)
            if application_id:
                q = q.where(RunORM.application_id == application_id)
                cq = cq.where(RunORM.application_id == application_id)
            if pipeline_id:
                q = q.where(RunORM.pipeline_id == pipeline_id)
                cq = cq.where(RunORM.pipeline_id == pipeline_id)

            total = s.exec(cq).one()
            rows = s.exec(q.offset(offset).limit(limit)).all()
            items = [
                Run(
                    id=orm.id,
                    application_id=orm.application_id,
                    pipeline_id=orm.pipeline_id,
                    step_results=[StepResult(**x) for x in (orm.step_results_json or [])],
                    final_status=orm.final_status,
                )
                for orm in rows
            ]
            return items, int(total)
