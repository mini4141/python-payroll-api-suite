from alembic import context
from sqlalchemy import create_engine

from common.config import settings
from common.db import Base

url = settings().database_url.replace("+asyncpg", "+psycopg")
engine = create_engine(url)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
