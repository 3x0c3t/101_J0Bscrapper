from dataclasses import dataclass
from typing import Optional


@dataclass
class Job:

    title: str
    company: str
    location: Optional[str]
    description: Optional[str]
    url: str
    source: str

    salary: Optional[str] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_period: Optional[str] = None
    contract: Optional[str] = None
    remote: Optional[str] = None
    published_at: Optional[str] = None

    def to_dict(self):
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "description": self.description,
            "url": self.url,
            "source": self.source,
            "salary": self.salary,
            "salary_min": self.salary_min,
            "salary_max": self.salary_max,
            "salary_currency": self.salary_currency,
            "salary_period": self.salary_period,
            "contract": self.contract,
            "remote": self.remote,
            "published_at": self.published_at,
        }