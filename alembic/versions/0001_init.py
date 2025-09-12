"""init tables
Revision ID: 0001
Revises:
Create Date: 2025-09-11 00:00:00
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "applications",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("applicant_name", sa.String(), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("monthly_income", sa.Float(), nullable=False),
        sa.Column("declared_debts", sa.Float(), nullable=False),
        sa.Column("country", sa.String(), nullable=False),
        sa.Column("loan_purpose", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "pipelines",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("steps_json", sa.JSON(), nullable=False),
        sa.Column("terminal_rules_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("name", name="uq_pipelines_name"),
    )

    op.create_table(
        "runs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "application_id",
            sa.String(),
            sa.ForeignKey("applications.id"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "pipeline_id", sa.String(), sa.ForeignKey("pipelines.id"), nullable=False, index=True
        ),
        sa.Column("step_results_json", sa.JSON(), nullable=False),
        sa.Column("final_status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade():
    op.drop_table("runs")
    op.drop_table("pipelines")
    op.drop_table("applications")
