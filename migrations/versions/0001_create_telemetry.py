import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        "telemetry_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column("service", sa.String(100), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("endpoint", sa.String(500), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("latency_ms", sa.Float(), nullable=False),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.CheckConstraint(
            "status_code BETWEEN 100 AND 599",
            name="ck_telemetry_status",
        ),
        sa.CheckConstraint(
            "latency_ms >= 0 AND latency_ms < 'Infinity'::double precision",
            name="ck_telemetry_latency",
        ),
    )

    op.create_index(
        "ix_telemetry_service_timestamp",
        "telemetry_events",
        ["service", "timestamp"],
    )

    op.create_table(
        "telemetry_revision",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version", sa.BigInteger(), nullable=False),
    )

    op.execute("INSERT INTO telemetry_revision (id, version) VALUES (1, 0)")


def downgrade():

    op.drop_table("telemetry_revision")

    op.drop_index(
        "ix_telemetry_service_timestamp",
        table_name="telemetry_events",
    )

    op.drop_table("telemetry_events")
