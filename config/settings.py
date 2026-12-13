import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "101_J0Bscrapper")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{BASE_DIR / 'data' / 'jobs.db'}"
)

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

USER_AGENT = "3x0c3t-JobScraper/1.0"
