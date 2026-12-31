# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Reusable PostgreSQL connection. Run directly for a read-only check."""
import os
from pathlib import Path

import certifi
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool


def build_engine() -> Engine:
    """Build an engine without opening a connection or creating tables."""
    raw = os.getenv("DATABASE_URL") or dotenv_values(
        Path(__file__).with_name(".env"), interpolate=False
    ).get("DATABASE_URL")
    if not raw:
        raise ValueError("Missing DATABASE_URL")
    url = make_url(raw)
    if url.drivername != "postgresql" or not url.host or not url.database:
        raise ValueError("Expected a PostgreSQL URL with a host and database")
    return create_engine(
        url.set(drivername="postgresql+psycopg"),
        poolclass=NullPool,  # Close idle connections between development runs.
        hide_parameters=True,
        connect_args={
            "sslmode": "verify-full",
            "sslrootcert": certifi.where(),
            "channel_binding": "require",
            "connect_timeout": 15,
        },
    )


def check_connection() -> None:
    engine = build_engine()
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()
            if result != 1:
                raise RuntimeError("Unexpected query result")
            print("Secure PostgreSQL connection successful.")
            print("Test query result:", result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        check_connection()
    except (ValueError, SQLAlchemyError, OSError, RuntimeError) as error:
        # Raw driver messages may contain private connection details.
        raise SystemExit(f"Connection check failed ({type(error).__name__}). "
                         "Check DATABASE_URL and network access.") from None
