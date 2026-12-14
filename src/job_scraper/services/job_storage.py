import logging

from datetime import datetime, timezone

from sqlalchemy import select

from job_scraper.database.connection import SessionLocal
from job_scraper.database.models import JobRecord

from job_scraper.services.url_normalization import normalize_url
from job_scraper.services.deduplication import remove_duplicates
from job_scraper.services.salary_parser import (
    parse_salary,
    normalize_salary_period,
)


logger = logging.getLogger(__name__)


def utc_now():
    return datetime.now(timezone.utc)



def to_text(value):
    """Convertit les valeurs collectées en données compatibles SQL."""

    if value is None:
        return None

    if isinstance(value, (list, tuple, set)):
        return ", ".join(
            str(item).strip()
            for item in value
            if item is not None
        )

    if isinstance(value, dict):
        import json
        return json.dumps(value, ensure_ascii=False)

    return str(value).strip()


def save_jobs(jobs):

    jobs = remove_duplicates(jobs)

    stats = {
        "received": len(jobs),
        "inserted": 0,
        "updated": 0,
        "errors": 0
    }

    session = SessionLocal()

    try:

        now = utc_now()

        for job in jobs:

            try:

                url = normalize_url(to_text(job.url))

                if not url:
                    continue

                salary_raw = to_text(job.salary)
                parsed_salary = parse_salary(salary_raw)

                salary_min = (
                    job.salary_min
                    if job.salary_min is not None
                    else parsed_salary["salary_min"]
                )

                salary_max = (
                    job.salary_max
                    if job.salary_max is not None
                    else parsed_salary["salary_max"]
                )

                salary_currency = (
                    to_text(job.salary_currency)
                    or parsed_salary["salary_currency"]
                )

                salary_period = (
                    normalize_salary_period(job.salary_period)
                    or parsed_salary["salary_period"]
                )

                existing = session.scalar(
                    select(JobRecord).where(
                        JobRecord.url == url
                    )
                )

                if existing:

                    existing.title = to_text(job.title)
                    existing.company = to_text(job.company) or "Unknown"
                    existing.location = to_text(job.location)
                    existing.description = to_text(job.description)
                    existing.source = to_text(job.source)
                    # Preserve existing salary data when collectors
                    # do not provide new information.
                    if salary_raw:
                        existing.salary = salary_raw

                    if salary_min is not None:
                        existing.salary_min = salary_min

                    if salary_max is not None:
                        existing.salary_max = salary_max

                    if salary_currency:
                        existing.salary_currency = salary_currency

                    if salary_period:
                        existing.salary_period = salary_period
                    existing.contract = to_text(job.contract)
                    existing.remote = to_text(job.remote)
                    existing.published_at = to_text(job.published_at)

                    existing.last_seen_at = now
                    existing.last_checked_at = now
                    existing.is_active = True

                    stats["updated"] += 1

                else:

                    record = JobRecord(
                        title=to_text(job.title),
                        company=to_text(job.company) or "Unknown",
                        location=to_text(job.location),
                        description=to_text(job.description),
                        url=url,
                        source=to_text(job.source),
                        salary=salary_raw,
                        salary_min=salary_min,
                        salary_max=salary_max,
                        salary_currency=salary_currency,
                        salary_period=salary_period,
                        contract=to_text(job.contract),
                        remote=to_text(job.remote),
                        published_at=to_text(job.published_at),
                        first_seen_at=now,
                        last_seen_at=now,
                        last_checked_at=now,
                        is_active=True
                    )

                    session.add(record)

                    stats["inserted"] += 1

            except Exception as error:

                logger.exception(
                    "Error saving job %s: %s",
                    getattr(job, "title", "Unknown"),
                    error
                )

                stats["errors"] += 1

        session.commit()

    except Exception:

        session.rollback()

        logger.exception("Database transaction failed")

        raise

    finally:

        session.close()

    logger.info(
        "Storage: %d inserted, %d updated, %d errors",
        stats["inserted"],
        stats["updated"],
        stats["errors"]
    )

    return stats


def get_jobs(
    active_only=True,
    limit=100,
    offset=0
):

    session = SessionLocal()

    try:

        query = select(JobRecord)

        if active_only:
            query = query.where(
                JobRecord.is_active.is_(True)
            )

        query = (
            query
            .order_by(JobRecord.first_seen_at.desc())
            .limit(limit)
            .offset(offset)
        )

        return session.scalars(query).all()

    finally:

        session.close()


def get_job_by_url(url):

    url = normalize_url(url)

    if not url:
        return None

    session = SessionLocal()

    try:

        return session.scalar(
            select(JobRecord).where(
                JobRecord.url == url
            )
        )

    finally:

        session.close()


def get_statistics():

    from sqlalchemy import func, case

    session = SessionLocal()

    try:

        total = session.scalar(
            select(func.count(JobRecord.id))
        )

        active = session.scalar(
            select(func.count(JobRecord.id)).where(
                JobRecord.is_active.is_(True)
            )
        )

        inactive = session.scalar(
            select(func.count(JobRecord.id)).where(
                JobRecord.is_active.is_(False)
            )
        )

        sources = session.execute(
            select(
                JobRecord.source,
                func.count(JobRecord.id)
            )
            .group_by(JobRecord.source)
        ).all()

        return {
            "total": total or 0,
            "active": active or 0,
            "inactive": inactive or 0,
            "sources": {
                source: count
                for source, count in sources
            }
        }

    finally:

        session.close()
