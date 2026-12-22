import logging
import time

from sqlalchemy import text

from cloudops_analytics_engine.db import get_session_factory
from cloudops_analytics_engine.jobs import (
    claim_job,
    complete_job,
    fail_job,
)
from cloudops_analytics_engine.repository import get_summary

logger = logging.getLogger(__name__)


def main() -> None:

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )

    factory = get_session_factory()

    logger.info("Analytics job worker started")

    while True:
        with factory.begin() as session:
            claim = claim_job(session)

        if claim is None:
            time.sleep(1)

            continue

        logger.info(
            "Processing job %s, attempt %d",
            claim.id,
            claim.attempts,
        )

        try:
            with factory.begin() as session:
                session.execute(text("SET LOCAL statement_timeout = '60s'"))

                result = get_summary(
                    session,
                    claim.service,
                )

            with factory.begin() as session:
                completed = complete_job(
                    session,
                    claim,
                    result,
                )

            if completed:
                logger.info("Job %s completed", claim.id)

            else:
                logger.warning("Job lease expired")

        except Exception:
            logger.exception("Analytics job failed")

            with factory.begin() as session:
                fail_job(session, claim)


if __name__ == "__main__":
    main()
