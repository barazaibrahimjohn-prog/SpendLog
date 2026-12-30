import pytest

from spendlog import db
from spendlog.web import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    return app.test_client()
    
    
def test_list_starts_empty(client):
    response = client.get("/api/expenses")
    assert response.status_code == 200
    assert response.get_json() == []
    
    
def test_add_then_list(client):
    response = client.post(
        "/api/expenses",
        json={"date": "2026-12-01", "amount": 80, "category": "Food", "note": "tea"},
    )
    assert response.status_code == 201
    assert response.get_json() == {"id": 1}
    rows = client.get("/api/expenses").get_json()
    assert len(rows) == 1
    assert rows[0]["category"] == "food"
    assert rows[0]["amount"] == 80
    
    
def test_add_missing_field_returns_400(client):
    response = client.post("/api/expenses", json={"amount": 10})
    assert response.status_code == 400
    assert "missing field" in response.get_json()["error"]
    
    
def test_add_bad_amount_returns_400(client):
    response = client.post(
        "api/expenses",
        json={"date": "2026-12-01", "amount": -5, "category": "food"},
    )
    assert response.status_code == 400
    
    
def test_add_bad_date_returns_400(client):
    response = client.post(
        "/api/expenses",
        json={"date": "yesterday", "amount": 5, "category": "food"},
    )
    assert response.status_code == 400
    
    
def test_delete_expense(client):
    client.post(
        "/api/expenses",
        json={"date": "2026-12-01", "amount": 10, "category": "food"}
    )
    assert client.delete("/api/expenses/1").status_code == 204
    assert client.get("/api/expenses").get_json() == []
    
    
def test_delete_missing_returns_404(client):
    response = client.delete("/api/expenses/99")
    assert response.status_code == 404
    assert response.get_json() == {"error": "not found"}
    
    
def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"SpendLog" in response.data
    
    
def test_summary_reports_over_budget(client):
    client.post(
        "/api/expenses",
        json={"date": "2026-12-01", "amount": 150, "category": "food"},
    )
    db.set_budget("food", 100)
    data = client.get("/api/summary?month=2026-12").get_json()
    assert data == [
        {"category": "food", "spent": 150.0, "budget": 100.0, "over_budget": True}
    ]
    
    
def test_summary_requires_valid_month(client):
    assert client.get("/api/summary").status_code == 400
    assert client.get("/api/summary?month=2026-13").status_code == 400
    
    
def make_expense(client):
    client.post(
        "api/expenses",
        json={"date": "2026-12-01", "amount": 10, "category": "food"},
    )
    
    
def test_update_expense(client):
    make_expense(client)
    response = client.put("/api/expenses/1", json={"amount": 25, "note": "dinner"})
    assert response.status_code == 200
    row = client.get("/api/expenses").get_json()[0]
    assert row["amount"] == 25
    assert row["note"] == "dinner"
    
    
def test_update_missing_returns_404(client):
    assert client.put("/api/expenses/99", json={"amount": 5}).status_code == 404
    
    
def test_update_without_fields_returns_400(client):
    make_expense(client)
    assert client.put("/api/expenses/1", json={}).status_code == 400
    
    
def test_update_bad_amount_returns_400(client):
    make_expense(client)
    assert client.put("/api/expenses/1", json={"amount": -1}).status_code == 400
    
    
def test_update_bad_date_returns_400(client):
    make_expense(client)
    assert client.put("/api/expenses/1", json={"date": "tomorrow"}).status_code == 400