from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy import and_, func, or_, select, text, update
from sqlalchemy.orm import Session

from cloudops_analytics_engine.db_models import AnalyticsJob

MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class JobClaim:
    id: UUID
    service: str | None
    token: UUID
    attempts: int


def create_job(
    session: Session,
    owner: str,
    service: str | None = None,
) -> UUID:

    job_id = uuid4()

    session.add(
        AnalyticsJob(
            id=job_id,
            owner=owner,
            service=service,
            status="queued",
            attempts=0,
        )
    )

    return job_id


def get_job(
    session: Session,
    job_id: UUID,
    owner: str,
) -> dict | None:

    job = session.scalar(
        select(AnalyticsJob).where(
            AnalyticsJob.id == job_id,
            AnalyticsJob.owner == owner,
        )
    )

    if job is None:
        return None

    return {
        "job_id": str(job.id),
        "service": job.service,
        "status": job.status,
        "attempts": job.attempts,
        "result": job.result,
        "error": job.error,
        "created_at": job.created_at.isoformat(),
    }


def claim_job(session: Session) -> JobClaim | None:

    # Mark exhausted, abandoned jobs as failed.
    session.execute(
        update(AnalyticsJob)
        .where(
            AnalyticsJob.status == "running",
            AnalyticsJob.lease_until <= func.now(),
            AnalyticsJob.attempts >= MAX_ATTEMPTS,
        )
        .values(
            status="failed",
            error="Maximum attempts exhausted",
            lease_token=None,
            lease_until=None,
        )
    )

    job = session.scalar(
        select(AnalyticsJob)
        .where(
            AnalyticsJob.attempts < MAX_ATTEMPTS,
            or_(
                and_(
                    AnalyticsJob.status == "queued",
                    AnalyticsJob.available_at <= func.now(),
                ),
                and_(
                    AnalyticsJob.status == "running",
                    AnalyticsJob.lease_until <= func.now(),
                ),
            ),
        )
        .order_by(
            AnalyticsJob.created_at,
            AnalyticsJob.id,
        )
        .with_for_update(skip_locked=True)
        .limit(1)
    )

    if job is None:
        return None

    token = uuid4()

    job.status = "running"
    job.attempts += 1
    job.lease_token = token
    job.error = None

    job.lease_until = func.now() + text("interval '120 seconds'")

    return JobClaim(
        id=job.id,
        service=job.service,
        token=token,
        attempts=job.attempts,
    )


def complete_job(
    session: Session,
    claim: JobClaim,
    result: dict,
) -> bool:

    completed = session.execute(
        update(AnalyticsJob)
        .where(
            AnalyticsJob.id == claim.id,
            AnalyticsJob.status == "running",
            AnalyticsJob.lease_token == claim.token,
            AnalyticsJob.lease_until > func.now(),
        )
        .values(
            status="succeeded",
            result=result,
            error=None,
            lease_token=None,
            lease_until=None,
        )
        .returning(AnalyticsJob.id)
    ).scalar_one_or_none()

    return completed is not None


def fail_job(
    session: Session,
    claim: JobClaim,
) -> bool:

    retry = claim.attempts < MAX_ATTEMPTS

    updated = session.execute(
        update(AnalyticsJob)
        .where(
            AnalyticsJob.id == claim.id,
            AnalyticsJob.status == "running",
            AnalyticsJob.lease_token == claim.token,
            AnalyticsJob.lease_until > func.now(),
        )
        .values(
            status="queued" if retry else "failed",
            available_at=(func.now() + text("interval '5 seconds'")),
            error="Analytics execution failed",
            lease_token=None,
            lease_until=None,
        )
        .returning(AnalyticsJob.id)
    ).scalar_one_or_none()

    return updated is not None
