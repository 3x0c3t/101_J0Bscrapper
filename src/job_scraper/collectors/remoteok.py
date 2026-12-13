import logging
import requests

from job_scraper.models.job import Job
from config.settings import USER_AGENT


logger = logging.getLogger(__name__)

API_URL = "https://remoteok.com/api"
TIMEOUT = 30


def collect():

    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(
            API_URL,
            headers=headers,
            timeout=TIMEOUT
        )

        response.raise_for_status()
        results = response.json()

    except requests.RequestException as error:
        logger.error("Remote OK HTTP error: %s", error)
        return []

    except ValueError as error:
        logger.error("Remote OK JSON error: %s", error)
        return []

    if not isinstance(results, list):
        logger.error("Remote OK: unexpected response format")
        return []

    jobs = []

    for item in results:

        if not isinstance(item, dict):
            continue

        title = item.get("position")
        url = item.get("url")

        if not title or not url:
            continue

        jobs.append(
            Job(
                title=title.strip(),
                company=item.get("company") or "Unknown",
                location=item.get("location"),
                description=item.get("description"),
                url=url.strip(),
                source="Remote OK",
                salary=item.get("salary"),
                published_at=item.get("date")
            )
        )

    logger.info("Remote OK: %d jobs collected", len(jobs))

    return jobs