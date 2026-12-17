import os
import pytest
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

os.environ.setdefault("SERVER_ADDR", "0.0.0.0")
os.environ.setdefault("SERVER_PORT", "8080")
os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "devopsLabs")

import user_backend.db.session as db_session
from user_backend.__main__ import app
from user_backend.models.user import User

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

db_session.engine = test_engine
db_session._session = TestSession

User.metadata.create_all(bind=test_engine)

client = TestClient(app)

BASE_URL = "/api/v1/users"


@pytest.fixture(autouse=True)
def clean_db():
    """Очистка таблицы пользователей перед каждым тестом."""
    with TestSession() as session:
        session.execute(delete(User))
        session.commit()
    yield


def test_create_user():
    """Создание пользователя"""
    response = client.post(
        f"{BASE_URL}/",
        json={"name": "Ivan Ivanov", "age": 30, "male": True},
    )
    assert response.status_code == 201
    user_id = response.json()
    assert isinstance(user_id, int)


def test_get_existed_user():
    """Получение существующего пользователя по id"""
    created = client.post(
        f"{BASE_URL}/",
        json={"name": "Petr Petrov", "age": 25, "male": True},
    )
    user_id = created.json()

    response = client.get(f"{BASE_URL}/{user_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == user_id
    assert data["name"] == "Petr Petrov"
    assert data["age"] == 25
    assert data["male"] is True


def test_get_unexisted_user():
    """Получение несуществующего пользователя"""
    response = client.get(f"{BASE_URL}/999999")
    assert response.status_code == 404


def test_get_all_users():
    """Получение списка пользователей"""
    client.post(f"{BASE_URL}/", json={"name": "User 1", "age": 20, "male": True})
    client.post(f"{BASE_URL}/", json={"name": "User 2", "age": 22, "male": False})

    response = client.get(f"{BASE_URL}/")
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 2


def test_update_user():
    """Изменение пользователя (PUT, 204 No Content)"""
    created = client.post(
        f"{BASE_URL}/",
        json={"name": "Old Name", "age": 20, "male": False},
    )
    user_id = created.json()

    response = client.put(
        f"{BASE_URL}/{user_id}",
        json={"name": "Andreev Michael", "age": 21, "male": True},
    )
    assert response.status_code == 204

    changed = client.get(f"{BASE_URL}/{user_id}")
    assert changed.status_code == 200
    data = changed.json()
    assert data["name"] == "Andreev Michael"
    assert data["age"] == 21
    assert data["male"] is True


def test_delete_user():
    """Удаление пользователя (DELETE без /{id}, user_id в query)"""
    created = client.post(
        f"{BASE_URL}/",
        json={"name": "To Delete", "age": 22, "male": True},
    )
    user_id = created.json()

    response = client.delete(BASE_URL, params={"user_id": user_id})
    assert response.status_code == 204

    deleted = client.get(f"{BASE_URL}/{user_id}")
    assert deleted.status_code == 404
	
