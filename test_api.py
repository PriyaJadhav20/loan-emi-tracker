from datetime import date

import pytest
from fastapi.testclient import TestClient

from main import TOKEN, add_months, app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return TestClient(app, headers={"Authorization": f"Bearer {TOKEN}"})


def test_full_flow(client):
    member = {"name": "Asha", "emp_id": "E1", "salary": 50000}
    member_id = client.post("/api/members", json=member).json()["id"]
    assert client.post("/api/members", json=member).status_code == 409

    loan = client.post("/api/loans", json={"member_id": member_id, "principal": 100000, "months": 2}).json()
    url = f"/api/loans/{loan['id']}"
    assert client.post(url + "/pay").json()["status"] == "Active"
    closed = client.post(url + "/pay").json()
    assert (closed["status"], closed["outstanding"]) == ("Closed", 0)
    assert client.get("/api/report").json()[0]["outstanding"] == 0
    assert "Asha" in client.get("/api/report.csv").text


def test_rejects_bad_requests(client):
    assert client.post("/api/members", json={"name": "  ", "emp_id": "E2", "salary": 1}).status_code == 422
    assert client.post("/api/loans", json={"member_id": 1, "principal": 100, "months": 0}).status_code == 422
    assert client.post("/api/loans", json={"member_id": 99, "principal": 100, "months": 1}).status_code == 404
    assert client.get("/api/members", headers={"Authorization": ""}).status_code == 401


def test_month_end_due_date():
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
