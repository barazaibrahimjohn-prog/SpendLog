import pytest

from spendlog import db


def test_category_names_are_normalised():
    first = db.get_or_create_category("  Food ")
    second = db.get_or_create_category("food")
    assert first == second
    assert [c["name"] for c in db.list_categories()] == ["food"]
    
    
def test_empty_category_rejected():
    with pytest.raises(ValueError):
        db.get_or_create_category("   ")
        
        
def test_add_and_list_expense():
    new_id = db.add_expense("2026-12-01", 250, "Food", "lunch")
    rows = db.list_expenses()
    assert len(rows) == 1
    assert rows[0]["id"] == new_id
    assert rows[0]["amount"] == 250
    assert rows[0]["category"] == "food"
    
    
@pytest.mark.parametrize("bad", [0, -5, "abc"])
def test_bad_amounts_rejected(bad):
    with pytest.raises(ValueError):
        db.add_expense("2026-12-01", bad, "food")
        
        
def test_filter_by_month_and_category():
    db.add_expense("2026-11-30", 100, "food")        
    db.add_expense("2026-12-01", 200, "food")
    db.add_expense("2026-12-02", 300, "transport")
    assert len(db.list_expenses(month="2026-12")) == 2
    assert len(db.list_expenses(category="Food")) == 2
    only = db.list_expenses(month="2026-12", category="food")
    assert [r["amount"] for r in only] == [200]
    
    
def test_delete_expense():
    new_id = db.add_expense("2026-12-01", 50, "food")
    assert db.delete_expense(new_id) is True
    assert db.delete_expense(new_id) is False
    assert db.list_expenses() == []
    
    
def test_month_summary_and_budget():
    db.add_expense("2026-12-01", 150, "food")
    db.add_expense("2026-12-05", 100, "food")
    db.add_expense("2026-11-20", 999, "food")
    db.set_budget("food", 200)
    summary = db.month_summary("2026-12")
    assert len(summary) == 1
    assert summary[0]["spent"] == 250
    assert summary[0]["budget"] == 200
    assert summary[0]["over_budget"] is True
    
    
def test_budget_update_replaces_old_limit():
    db.set_budget("food", 100)
    db.set_budget("food", 500)
    db.add_expense("2026-12-01", 300, "food")
    summary = db.month_summary("2026-12")
    assert summary[0]["budget"] == 500
    assert summary[0]["over_budget"] is False
    
    
def test_budget_only_category_shows_in_summary():
    db.set_budget("rent", 1000)
    summary = db.month_summary("2026-12")
    assert summary[0]["category"] == "rent"
    assert summary[0]["spent"] == 0
    
    
def test_update_expense_changes_only_given_fields():
    new_id = db.add_expense("2026-12-01", 100, "food", "tea")
    assert db.update_expense(new_id, amount=150) is True
    row = db.list_expenses()[0]
    assert row["amount"] == 150
    assert row["note"] == "tea"
    assert row["category"] == "food"
    
    
def test_update_expense_can_change_category():
    new_id = db.add_expense("2026-12-01", 100, "food")
    db.update_expense(new_id, category="Transport")
    assert db.list_expenses()[0]["category"] == "transport"
    
    
def test_update_missing_expense_returns_false():
    assert db.update_expense(999, amount=10) is False


def test_update_rejects_bad_amount():
    new_id = db.add_expense("2026-12-01", 100, "food")
    with pytest.raises(ValueError):
        db.update_expense(new_id, amount=-1)
        
        
def test_db_path_env_override(monkeypatch, tmp_path):
    target = str(tmp_path / "custom.db")
    monkeypatch.setenv("SPENDLOG_DB", target)
    assert db.default_db_path() == target
    
    
def test_update_requires_at_least_one_field():
    new_id = db.add_expense("2026-12-01", 100, "food")
    with pytest.raises(ValueError):
        db.update_expense(new_id)
        
        
def test_update_note_and_date():
    new_id = db.add_expense("2026-12-01", 100, "food")
    db.update_expense(new_id, note="late", spent_on="2026-12-09")
    row = db.list_expenses()[0]
    assert row["note"] == "late"
    assert row["spent_on"] == "2026-12-09"