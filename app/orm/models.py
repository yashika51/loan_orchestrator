from __future__ import annotations
from datetime import datetime
from sqlalchemy import Column, UniqueConstraint
from sqlalchemy import JSON as SAJSON
from sqlmodel import SQLModel, Field as ORMField


class ApplicationORM(SQLModel, table=True):
    __tablename__ = "applications"
    id: str = ORMField(primary_key=True, index=True)
    applicant_name: str
    amount: float
    monthly_income: float
    declared_debts: float
    country: str
    loan_purpose: str | None = None
    created_at: datetime = ORMField(default_factory=datetime.utcnow, nullable=False)


class PipelineORM(SQLModel, table=True):
    __tablename__ = "pipelines"
    __table_args__ = (UniqueConstraint("name", name="uq_pipelines_name"),)
    id: str = ORMField(primary_key=True, index=True)
    name: str
    steps_json: list = ORMField(default_factory=list, sa_column=Column(SAJSON, nullable=False))
    terminal_rules_json: list = ORMField(
        default_factory=list, sa_column=Column(SAJSON, nullable=False)
    )
    created_at: datetime = ORMField(default_factory=datetime.utcnow, nullable=False)


class RunORM(SQLModel, table=True):
    __tablename__ = "runs"
    id: str = ORMField(primary_key=True, index=True)
    application_id: str = ORMField(index=True, foreign_key="applications.id")
    pipeline_id: str = ORMField(index=True, foreign_key="pipelines.id")
    step_results_json: list = ORMField(
        default_factory=list, sa_column=Column(SAJSON, nullable=False)
    )
    final_status: str
    created_at: datetime = ORMField(default_factory=datetime.utcnow, nullable=False)
