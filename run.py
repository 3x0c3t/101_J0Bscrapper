import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(BASE_DIR / "src"))
sys.path.insert(0, str(BASE_DIR))

from job_scraper.api import create_app
from job_scraper.database.connection import init_db

init_db()

app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5005,
        debug=False,
        threaded=True
    )
