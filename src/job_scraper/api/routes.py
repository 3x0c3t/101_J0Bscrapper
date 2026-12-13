import logging
import threading

from datetime import datetime, timezone

from flask import Blueprint, jsonify, render_template, request
from sqlalchemy import select, func, or_

from job_scraper.database.connection import SessionLocal
from job_scraper.database.models import JobRecord
from job_scraper.services.job_storage import save_jobs

from job_scraper.collectors import remoteok, jobicy, weworkremotely


logger = logging.getLogger(__name__)

api = Blueprint("api", __name__)

collectors = [
    ("Remote OK", remoteok.collect),
    ("Jobicy", jobicy.collect),
    ("We Work Remotely", weworkremotely.collect),
]

collection_lock = threading.Lock()

collection_status = {
    "running": False,
    "started_at": None,
    "finished_at": None,
    "collected": 0,
    "inserted": 0,
    "updated": 0,
    "errors": 0,
    "message": "Aucune collecte effectuée",
}


def serialize_job(job):
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "description": job.description,
        "url": job.url,
        "source": job.source,
        "salary": job.salary,
        "contract": job.contract,
        "remote": job.remote,
        "published_at": job.published_at,
        "first_seen_at": (
            job.first_seen_at.isoformat()
            if job.first_seen_at else None
        ),
        "last_seen_at": (
            job.last_seen_at.isoformat()
            if job.last_seen_at else None
        ),
        "is_active": job.is_active,
    }


def run_collection():
    jobs = []
    errors = []

    try:
        for name, collector in collectors:
            try:
                logger.info("Collecting: %s", name)
                results = collector()

                jobs.extend(results)

                logger.info("%s: %d jobs", name, len(results))

            except Exception as error:
                logger.exception("Collector failed: %s", name)
                errors.append(name)

        stats = save_jobs(jobs)

        with collection_lock:
            collection_status.update({
                "running": False,
                "finished_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "collected": len(jobs),
                "inserted": stats["inserted"],
                "updated": stats["updated"],
                "errors": stats["errors"] + len(errors),
                "message": "Collecte terminée"
            })

    except Exception as error:
        logger.exception("Collection failed")

        with collection_lock:
            collection_status.update({
                "running": False,
                "finished_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "message": str(error),
                "errors": collection_status["errors"] + 1
            })


@api.get("/")
def index():
    return render_template("index.html")


@api.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "application": "101_J0Bscrapper",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


@api.get("/api/jobs")
def list_jobs():
    session = SessionLocal()

    try:
        query = select(JobRecord).where(
            JobRecord.is_active.is_(True)
        )

        search = request.args.get("q", "").strip()
        source = request.args.get("source", "").strip()
        company = request.args.get("company", "").strip()
        location = request.args.get("location", "").strip()
        remote = request.args.get("remote", "").strip()

        if search:
            pattern = f"%{search}%"

            query = query.where(
                or_(
                    JobRecord.title.ilike(pattern),
                    JobRecord.company.ilike(pattern),
                    JobRecord.description.ilike(pattern),
                    JobRecord.location.ilike(pattern)
                )
            )

        if source:
            query = query.where(
                JobRecord.source == source
            )

        if company:
            query = query.where(
                JobRecord.company.ilike(f"%{company}%")
            )

        if location:
            query = query.where(
                JobRecord.location.ilike(f"%{location}%")
            )

        if remote:
            query = query.where(
                or_(
                    JobRecord.remote.ilike(f"%{remote}%"),
                    JobRecord.location.ilike(f"%{remote}%")
                )
            )

        total = session.scalar(
            select(func.count()).select_from(
                query.subquery()
            )
        )

        limit = min(
            max(request.args.get("limit", 20, type=int), 1),
            100
        )

        offset = max(
            request.args.get("offset", 0, type=int),
            0
        )

        jobs = session.scalars(
            query.order_by(
                JobRecord.first_seen_at.desc()
            ).limit(limit).offset(offset)
        ).all()

        return jsonify({
            "success": True,
            "total": total or 0,
            "limit": limit,
            "offset": offset,
            "jobs": [serialize_job(job) for job in jobs]
        })

    finally:
        session.close()


@api.get("/api/jobs/<int:job_id>")
def get_job(job_id):
    session = SessionLocal()

    try:
        job = session.get(JobRecord, job_id)

        if not job:
            return jsonify({
                "success": False,
                "error": "Annonce introuvable"
            }), 404

        return jsonify({
            "success": True,
            "job": serialize_job(job)
        })

    finally:
        session.close()


@api.get("/api/stats")
def statistics():
    session = SessionLocal()

    try:
        total = session.scalar(
            select(func.count(JobRecord.id))
        ) or 0

        active = session.scalar(
            select(func.count(JobRecord.id)).where(
                JobRecord.is_active.is_(True)
            )
        ) or 0

        sources = session.execute(
            select(
                JobRecord.source,
                func.count(JobRecord.id)
            )
            .where(JobRecord.is_active.is_(True))
            .group_by(JobRecord.source)
        ).all()

        companies = session.scalar(
            select(func.count(func.distinct(
                JobRecord.company
            ))).where(JobRecord.is_active.is_(True))
        ) or 0

        return jsonify({
            "success": True,
            "total": total,
            "active": active,
            "companies": companies,
            "sources": {
                name: count for name, count in sources
            }
        })

    finally:
        session.close()


@api.get("/api/collection/status")
def collection_status_endpoint():
    with collection_lock:
        return jsonify({
            "success": True,
            **collection_status
        })


@api.post("/api/collect")
def start_collection():
    with collection_lock:

        if collection_status["running"]:
            return jsonify({
                "success": False,
                "message": "Une collecte est déjà en cours"
            }), 409

        collection_status.update({
            "running": True,
            "started_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "finished_at": None,
            "collected": 0,
            "inserted": 0,
            "updated": 0,
            "errors": 0,
            "message": "Collecte en cours"
        })

    thread = threading.Thread(
        target=run_collection,
        daemon=True
    )

    thread.start()

    return jsonify({
        "success": True,
        "message": "Collecte démarrée"
    }), 202
