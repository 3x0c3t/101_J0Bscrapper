from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Text,
    Boolean,
    DateTime,
    Integer,
    Float,
    Index
)

from sqlalchemy.orm import Mapped, mapped_column

from job_scraper.database.connection import Base


def utc_now():
    return datetime.now(timezone.utc)


class JobRecord(Base):

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    company: Mapped[str] = mapped_column(
        String(255),
        default="Unknown",
        nullable=False
    )

    location: Mapped[str | None] = mapped_column(
        String(255)
    )

    description: Mapped[str | None] = mapped_column(
        Text
    )

    url: Mapped[str] = mapped_column(
        String(2048),
        unique=True,
        nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    salary: Mapped[str | None] = mapped_column(
        String(255)
    )

    salary_min: Mapped[float | None] = mapped_column(Float)

    salary_max: Mapped[float | None] = mapped_column(Float)

    salary_currency: Mapped[str | None] = mapped_column(
        String(10)
    )

    salary_period: Mapped[str | None] = mapped_column(
        String(20)
    )

    contract: Mapped[str | None] = mapped_column(
        String(255)
    )

    remote: Mapped[str | None] = mapped_column(
        String(255)
    )

    published_at: Mapped[str | None] = mapped_column(
        String(100)
    )

    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    __table_args__ = (
        Index("idx_jobs_source", "source"),
        Index("idx_jobs_company", "company"),
        Index("idx_jobs_active", "is_active"),
        Index("idx_jobs_published", "published_at"),
        Index("idx_jobs_salary_min", "salary_min"),
        Index("idx_jobs_salary_max", "salary_max"),
    )
