import logging

from job_scraper.collectors import remoteok
from job_scraper.collectors import jobicy
from job_scraper.collectors import weworkremotely

from job_scraper.services.deduplication import remove_duplicates


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)


def main():

    jobs = []

    collectors = [
        ("Remote OK", remoteok.collect),
        ("Jobicy", jobicy.collect),
        ("We Work Remotely", weworkremotely.collect),
    ]

    for name, collector in collectors:

        try:

            logging.info(f"Collecting: {name}")

            results = collector()

            logging.info(f"{len(results)} jobs collected")

            jobs.extend(results)

        except Exception as error:

            logging.error(f"{name}: {error}")

    jobs = remove_duplicates(jobs)

    print("\n======================================")
    print("       101_J0Bscrapper 1.0")
    print("======================================")

    print(f"\nTotal jobs: {len(jobs)}")

    for job in jobs[:30]:

        print("\n--------------------------------------")
        print(f"POSTE     : {job.title}")
        print(f"ENTREPRISE: {job.company}")
        print(f"LOCALISATION: {job.location}")
        print(f"SOURCE    : {job.source}")
        print(f"URL       : {job.url}")


if __name__ == "__main__":
    main()