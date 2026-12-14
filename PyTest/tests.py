import pytest
from fastapi.testclient import TestClient
from App.main import create_app

CLIENT = {"name": "Анна", "phone": "+79991234567"}

@pytest.fixture
def api(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path / 'test.db'}")) as client:
        yield client


@pytest.fixture
def client_id(api):
    return api.post("/clients", json=CLIENT).json()["id"]

def buy(api, client_id, plan_id):
    return api.post(f"/clients/{client_id}/memberships", json={"plan_id": plan_id})

def visit(api, client_id):
    return api.post(f"/clients/{client_id}/visits")

def test_duplicate_phone(api, client_id):
    assert api.post("/clients", json=CLIENT).status_code == 409

def test_visits_run_out(api, client_id):
    buy(api, client_id, 2)
    for left in range(7, -1, -1):
        assert visit(api, client_id).json()["visits_left"] == left
    response = visit(api, client_id)
    assert response.status_code == 400
    assert response.json()["detail"] == "Нет активного абонемента"

def test_unlimited(api, client_id):
    buy(api, client_id, 3)
    for _ in range(10):
        response = visit(api, client_id)
        assert response.status_code == 201
        assert response.json()["visits_left"] is None
    assert len(api.get(f"/clients/{client_id}/visits").json()) == 10

def test_second_membership(api, client_id):
    assert buy(api, client_id, 2).status_code == 201
    assert buy(api, client_id, 3).status_code == 409

def test_validation(api):
    response = api.post("/clients", json={"name": " ", "phone": "abc"})
    assert response.status_code == 422