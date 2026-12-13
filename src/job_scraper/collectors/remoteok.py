import requests

from job_scraper.models.job import Job
from config.settings import USER_AGENT


API_URL = "https://remoteok.com/api"


def collect():

    headers = {
        "User-Agent": USER_AGENT
    }

    try:
        response = requests.get(
            API_URL,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()
        results = response.json()

    except requests.RequestException as error:
        print(f"[Remote OK] Erreur HTTP : {error}")
        return []

    except ValueError as error:
        print(f"[Remote OK] Erreur JSON : {error}")
        return []

    if not isinstance(results, list):
        print("[Remote OK] Format de réponse inattendu.")
        return []

    jobs = []

    for item in results:

        if not isinstance(item, dict):
            continue

        if not item.get("position"):
            continue

        job = Job(
            title=item.get("position"),
            company=item.get("company") or "Unknown",
            location=item.get("location"),
            description=item.get("description"),
            url=item.get("url") or "",
            source="Remote OK",
            salary=item.get("salary"),
            published_at=item.get("date")
        )

        jobs.append(job)

    print(f"[Remote OK] {len(jobs)} offres collectées.")

    return jobs