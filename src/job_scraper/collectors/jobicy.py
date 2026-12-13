import logging
import requests

from job_scraper.models.job import Job
from config.settings import USER_AGENT


logger = logging.getLogger(__name__)

API_URL = "https://jobicy.com/api/v2/remote-jobs"
TIMEOUT = 30


def collect():

    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(
            API_URL,
            headers=headers,
            params={"count": 50},
            timeout=TIMEOUT
        )

        response.raise_for_status()
        results = response.json()

    except requests.RequestException as error:
        logger.error("Jobicy HTTP error: %s", error)
        return []

    except ValueError as error:
        logger.error("Jobicy JSON error: %s", error)
        return []

    if not isinstance(results, dict):
        logger.error("Jobicy: unexpected response format")
        return []

    items = results.get("jobs", [])

    if not isinstance(items, list):
        logger.error("Jobicy: invalid jobs format")
        return []

    jobs = []

    for item in items:

        if not isinstance(item, dict):
            continue

        title = item.get("jobTitle")
        url = item.get("url")

        if not title or not url:
            continue

        jobs.append(
            Job(
                title=title.strip(),
                company=item.get("companyName") or "Unknown",
                location=item.get("jobGeo"),
                description=item.get("jobDescription"),
                url=url.strip(),
                source="Jobicy",
                salary=item.get("annualSalary"),
                contract=item.get("jobType"),
                remote=item.get("jobGeo"),
                published_at=item.get("pubDate")
            )
        )

    logger.info("Jobicy: %d jobs collected", len(jobs))

    return jobs