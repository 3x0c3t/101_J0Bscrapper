import logging
import requests
import feedparser

from job_scraper.models.job import Job
from config.settings import USER_AGENT


logger = logging.getLogger(__name__)

RSS_URL = "https://weworkremotely.com/remote-jobs.rss"
TIMEOUT = 30


def collect():

    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(
            RSS_URL,
            headers=headers,
            timeout=TIMEOUT
        )

        response.raise_for_status()

        feed = feedparser.parse(response.content)

    except requests.RequestException as error:
        logger.error("We Work Remotely HTTP error: %s", error)
        return []

    if feed.bozo and not feed.entries:
        logger.error("We Work Remotely: invalid RSS feed")
        return []

    jobs = []

    for item in feed.entries:

        title = item.get("title", "").strip()
        url = item.get("link", "").strip()

        if not title or not url:
            continue

        # RSS titles sometimes use:
        # Company: Job title

        company = "Unknown"
        job_title = title

        if ": " in title:
            company, job_title = title.split(": ", 1)

        jobs.append(
            Job(
                title=job_title,
                company=company,
                location="Remote",
                description=item.get("summary", ""),
                url=url,
                source="We Work Remotely",
                remote="Worldwide",
                published_at=item.get("published")
            )
        )

    logger.info(
        "We Work Remotely: %d jobs collected",
        len(jobs)
    )

    return jobs