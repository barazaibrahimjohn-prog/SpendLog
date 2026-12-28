import csv

import pytest

from spendlog import cli


def run(*argv):
    return cli.main(list(argv))
    
    
def test_add_and_list_output(capsys):
    code = run("add", "250", "Food", "--note", "lunch", "--date", "2026-12-01")
    assert code == 0
    run("list")
    out = capsys.readouterr().out
    assert "Added expense #1" in out
    assert "lunch" in out
    assert "Total: 250.00" in out
    
    
def test_add_warns_when_over_budget(capsys):
    run("budget", "food", "100")
    run("add", "150", "food", "--date", "2026-12-03")
    out = capsys.readouterr().out
    assert "WARNING: over budget for food" in out
    
    
def test_invalid_amount_exists_with_error():
    with pytest.raises(SystemExit) as exc:
        run("add", "-5", "food")
    assert exc.value.code == 2
    
    
def test_invalid_date_exits_with_error():
    with pytest.raises(SystemExit) as exc:
        run("add", "10", "food", "--date", "2026-13-45")
    assert exc.value.code == 2
    
    
def test_delete_missing_returns_1(capsys):
    assert run("delete", "99") == 1
    assert "No expense with id 99" in capsys.readouterr().out
    
    
def test_delete_existing(capsys):
    run("add", "10", "food")
    assert run("delete", "1") == 0
    assert "Deleted expense #1" in capsys.readouterr().out
    
    
def test_summary_marks_over_budget(capsys):
    run("budget", "food", "100")
    run("add", "150", "food", "--date", "2026-12-03")
    capsys.readouterr().out
    run("summary", "--month", "2026-12")
    out = capsys.readouterr().out
    assert "OVER" in out
   
        
def test_summary_empty_month(capsys):
    run("summary", "--month", "2020-01")
    assert "Nothing recorded for 2020-01" in capsys.readouterr().out
    
    
def test_export_writes_csv(tmp_path):
    run("add", "40", "food", "--note", "tea", "--date", "2026-12-02")
    target = tmp_path / "out.csv"
    run("export", str(target))
    with open(target, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["id", "date", "amount", "category", "note"]
    assert rows[1][2] == "40.0"
    assert rows[1][4] == "tea"
