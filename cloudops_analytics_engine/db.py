import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def database_url() -> str:

    url = os.getenv("CLOUDOPS_DATABASE_URL")

    if not url:
        raise RuntimeError("CLOUDOPS_DATABASE_URL is not configured")

    return url


@lru_cache
def get_engine():

    return create_engine(
        database_url(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        connect_args={"connect_timeout": 5},
    )


@lru_cache
def get_session_factory():

    return sessionmaker(
        bind=get_engine(),
        expire_on_commit=False,
    )
