"""Creates the Payload CMS database (`cms`) next to `payroll` if missing. Waits for PostgreSQL first."""

import asyncio
import os

import asyncpg


async def main() -> None:
    url = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
    for attempt in range(60):
        try:
            conn = await asyncpg.connect(url)
            break
        except (OSError, asyncpg.PostgresError):
            if attempt == 59:
                raise
            await asyncio.sleep(3)
    try:
        if not await conn.fetchval("select 1 from pg_database where datname = 'cms'"):
            await conn.execute("create database cms")
            print("ensure_db: created database cms")
        else:
            print("ensure_db: database cms exists")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
