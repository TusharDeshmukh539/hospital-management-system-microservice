import sys
from pathlib import Path

# project root = three folders above this file (so "services" and "shared" can be imported)
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from alembic import context

from services.appointment_service.app import models  # noqa: F401  (so the tables are known)
from services.appointment_service.app.database import Base, engine

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
