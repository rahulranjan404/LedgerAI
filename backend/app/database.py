from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

is_sqlite = settings.database_url.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}

# pool_pre_ping + pool_recycle matter specifically for Supabase (and most
# managed Postgres): the scheduler's background job holds the process open
# indefinitely, and a connection that's been idle for a while (e.g. between
# reminder ticks) can get silently dropped by Supabase's connection pooler.
# Without these settings you'd intermittently see "SSL connection has been
# closed unexpectedly" errors from the scheduler. SQLite doesn't need this.
engine_kwargs = {} if is_sqlite else {"pool_pre_ping": True, "pool_recycle": 300}

engine = create_engine(settings.database_url, connect_args=connect_args, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and closes it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Called once on app startup. Fine for an MVP; if
    you outgrow this, switch to Alembic migrations instead of create_all."""
    from app import models  # noqa: F401 (ensures models are registered)
    Base.metadata.create_all(bind=engine)
