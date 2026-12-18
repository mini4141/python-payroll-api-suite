"""Idempotent demo data: country rates and 50 employees in five cost centres; Kafka topics; the S3 bucket."""

import asyncio
import random

from sqlalchemy import func, select

from common import kafka
from common.db import CountryRate, Employee, sessions
from common.storage import ensure_bucket

RATES = {  # flat demo rates in basis points (income tax, employer contribution); not real tax rules
    "DE": (3000, 2000),
    "ES": (2400, 3000),
    "NL": (3700, 1800),
    "FR": (2800, 4200),
    "IE": (2500, 1100),
    "PT": (2300, 2375),
    "IT": (2700, 3000),
}
COST_CENTRES = ["Engineering", "Sales", "Operations", "Finance", "Customer Support"]
FIRST = [
    "Ana",
    "Ben",
    "Chloe",
    "Diego",
    "Elif",
    "Finn",
    "Greta",
    "Hugo",
    "Ines",
    "Jonas",
    "Kai",
    "Lena",
    "Marco",
    "Nora",
    "Omar",
    "Pia",
    "Quentin",
    "Rosa",
    "Sven",
    "Tara",
    "Ugo",
    "Vera",
    "Wim",
    "Xenia",
    "Yara",
]
LAST = ["Schmidt", "Garcia", "de Vries", "Martin", "Murphy", "Silva", "Rossi", "Becker", "Lopez", "Janssen"]


async def seed() -> None:
    async with sessions()() as db:
        for country, (tax, employer) in RATES.items():
            await db.merge(CountryRate(country=country, tax_rate_bp=tax, employer_rate_bp=employer))
        await db.flush()
        if (await db.execute(select(func.count(Employee.id)))).scalar_one() == 0:
            rng = random.Random(42)
            for i in range(50):
                db.add(
                    Employee(
                        name=f"{FIRST[i % len(FIRST)]} {LAST[(i * 7) % len(LAST)]}",
                        country=list(RATES)[i % len(RATES)],
                        cost_centre=COST_CENTRES[i % len(COST_CENTRES)],
                        salary_minor=rng.randrange(350_000, 950_000, 500),
                        currency="EUR",
                    )
                )
        await db.commit()
        count = (await db.execute(select(func.count(Employee.id)))).scalar_one()
    await kafka.ensure_topics()
    await asyncio.to_thread(ensure_bucket)
    print(f"seed: {len(RATES)} country rates, {count} employees, topics {kafka.TOPICS}, bucket ready")


if __name__ == "__main__":
    asyncio.run(seed())
