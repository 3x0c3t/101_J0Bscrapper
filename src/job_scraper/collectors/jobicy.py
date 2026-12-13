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

        salary_min = item.get("salaryMin")
        salary_max = item.get("salaryMax")
        salary_currency = item.get("salaryCurrency")
        salary_period = item.get("salaryPeriod")

        salary = item.get("annualSalary")

        if salary_min is not None or salary_max is not None:

            minimum = salary_min if salary_min is not None else "?"
            maximum = salary_max if salary_max is not None else "?"

            salary = f"{minimum} - {maximum}"

            if salary_currency:
                salary += f" {salary_currency}"

            if salary_period:
                salary += f" / {salary_period}"

        jobs.append(
            Job(
                title=title.strip(),
                company=item.get("companyName") or "Unknown",
                location=item.get("jobGeo"),
                description=item.get("jobDescription"),
                url=url.strip(),
                source="Jobicy",

                salary=salary,
                salary_min=salary_min,
                salary_max=salary_max,
                salary_currency=salary_currency,
                salary_period=salary_period,

                contract=item.get("jobType"),
                remote=item.get("jobGeo"),
                published_at=item.get("pubDate")
            )
        )

    logger.info("Jobicy: %d jobs collected", len(jobs))

    return jobs