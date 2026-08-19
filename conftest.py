import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.config import settings
from app.main import app

# Uses the same Postgres instance as dev but a disposable schema-less test DB.
# Point TEST_DATABASE_URL at a throwaway database before running pytest, e.g.:
#   postgresql+psycopg2://stripes:pass@localhost:5432/stripes_pos_test
import os
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", settings.DATABASE_URL.replace("stripes_pos", "stripes_pos_test"))

engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
