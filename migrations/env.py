# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Use the project's verified PostgreSQL connection for Alembic."""
from logging.config import fileConfig

from alembic import context

from database import build_engine
from models import Base

if context.config.config_file_name:
    fileConfig(context.config.config_file_name)

# Set this to Base.metadata once the SQLAlchemy models are defined.
target_metadata = Base.metadata


def run_offline():
    """Generate PostgreSQL SQL without credentials or a network connection."""
    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_online():
    """Reuse database.py so credentials stay out of alembic.ini."""
    engine = build_engine()
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
