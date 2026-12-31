"""Unit tests for the Task API. Run with: pytest"""
import os

import pytest

# Use a separate database so tests never erase your real tasks.
os.environ["DATABASE_URL"] = "sqlite:///./test_tasks.db"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import Base, app, engine  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    """Start every test with an empty table."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def make_task(**overrides):
    data = {"title": "Finish essay", "due_date": "2027-01-15", "priority": "high"}
    data.update(overrides)
    return client.post("/api/v1/tasks", json=data)


def test_create_task_returns_201():
    res = make_task()
    assert res.status_code == 201
    body = res.json()
    assert body["title"] == "Finish essay"
    assert body["status"] == "todo"  # default
    assert "id" in body


def test_create_task_without_title_returns_400():
    res = client.post("/api/v1/tasks", json={"priority": "low"})
    assert res.status_code == 400
    assert res.json()["error"] == "Bad Request"


def test_list_and_read_tasks():
    task_id = make_task().json()["id"]
    assert len(client.get("/api/v1/tasks").json()) == 1
    res = client.get(f"/api/v1/tasks/{task_id}")
    assert res.status_code == 200
    assert res.json()["id"] == task_id


def test_read_missing_task_returns_404():
    res = client.get("/api/v1/tasks/999")
    assert res.status_code == 404
    assert res.json()["error"] == "Not Found"


def test_update_task():
    task_id = make_task().json()["id"]
    res = client.put(
        f"/api/v1/tasks/{task_id}",
        json={"title": "Finish essay", "status": "done"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "done"


def test_delete_task():
    task_id = make_task().json()["id"]
    assert client.delete(f"/api/v1/tasks/{task_id}").status_code == 204
    assert client.get(f"/api/v1/tasks/{task_id}").status_code == 404
