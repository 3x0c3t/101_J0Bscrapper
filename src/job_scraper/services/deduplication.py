from job_scraper.services.url_normalization import normalize_url


def remove_duplicates(jobs):

    unique_jobs = {}

    for job in jobs:

        key = normalize_url(job.url)

        if not key:
            continue

        job.url = key

        if key not in unique_jobs:
            unique_jobs[key] = job

    return list(unique_jobs.values())
