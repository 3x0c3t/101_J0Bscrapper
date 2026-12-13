from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config.settings import DATABASE_URL


class Base(DeclarativeBase):
    pass


url = make_url(DATABASE_URL)

engine_options = {
    "pool_pre_ping": True
}

if url.get_backend_name() == "sqlite":

    engine_options["connect_args"] = {
        "check_same_thread": False
    }

    if url.database and url.database != ":memory:":
        Path(url.database).expanduser().resolve().parent.mkdir(
            parents=True,
            exist_ok=True
        )


engine = create_engine(
    DATABASE_URL,
    **engine_options
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def get_session():
    return SessionLocal()


def init_db():
    from job_scraper.database import models

    Base.metadata.create_all(bind=engine)

    return True
