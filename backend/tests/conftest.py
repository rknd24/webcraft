import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pytest

# conftest.py の、app を読み込む行より、前に
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-do-not-use-in-production-0123456789" #appを読み込んだ瞬間にload_dotenvを呼んでしまうから

from app.main import app
from app.database import get_db
from fastapi.testclient import TestClient

load_dotenv()
TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
test_engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(test_engine)

@pytest.fixture
def db_session():
    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def get_test_db():
        yield db_session
    app.dependency_overrides[get_db] = get_test_db
    yield TestClient(app)
    app.dependency_overrides.clear()




    