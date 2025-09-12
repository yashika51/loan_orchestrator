from contextlib import contextmanager
from sqlmodel import SQLModel, create_engine, Session
from .config import settings
import os

connect_args = {}
database_url = settings.database_url

if database_url.startswith("sqlite"):
    # Ensure ./data exists so SQLite file can persist via a volume mount
    os.makedirs("./data", exist_ok=True)
    connect_args = {"check_same_thread": False}

engine = create_engine(database_url, echo=False, connect_args=connect_args)


def init_db():
    SQLModel.metadata.create_all(engine)


@contextmanager
def session_scope():
    with Session(engine) as session:
        yield session
