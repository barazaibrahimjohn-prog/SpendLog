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
    
    
def test_edit_updates_expenses(capsys):
    run("add", "100", "food", "--date", "2026-12-01")
    assert run("edit", "1", "--amount", "175", "--note", "dinner") == 0
    capsys.readouterr()
    run("list")
    out = capsys.readouterr().out
    assert "175.00" in out
    assert "dinner" in out
    

def test_edit_missing_expense_returns_1(capsys):
    assert run("edit", "42", "--amount", "10") == 1
    assert "No expense with id 42" in capsys.readouterr().out
    
    
def test_edit_without_changes_returns_1(capsys):
    run("add", "100", "food")
    capsys.readouterr()
    assert run("edit", "1") == 1
    assert "Nothing to change" in capsys.readouterr().out
    
    
def test_report_shows_shares_and_bars(capsys):
    run("add", "300", "food", "--date", "2026-12-01")
    run("add", "100", "transport", "--date", "2026-12-02")
    capsys.readouterr()
    run("report", "--month", "2026-12")
    out = capsys.readouterr().out
    assert "75.0%" in out
    assert "25.0%" in out
    assert "400.00" in out
    
    
def test_report_empty_month(capsys):
    run("report", "--month", "2020-01")
    assert "Nothing recorded for 2020-01" in capsys.readouterr().out
    
    
def test_import_adds_good_rows_and_skips_bad(tmp_path, capsys):
    source = tmp_path / "in.csv"
    source.write_text(
        "date,amount,category,note\n"
        "2026-12-01,50,food,lunch\n"
        "2026-12-02,abc,food,bad amount\n"
        "not-a-date,20,transport,bad date\n"
        "2026-12-03,70,transport,matatu\n",
        encoding="utf-8",
    )
    assert run("import", str(source)) == 0
    assert "Imported 2 expenses, skipped 2" in capsys.readouterr().out
    run("list")
    assert "Total: 120.00" in capsys.readouterr().out
    
    
def test_import_missing_file_returns_1(capsys):
    assert run("import", "no-such-file.csv") == 1    
    assert "File not found" in capsys.readouterr().out
    
    
def test_invalid_month_exits_with_error():
    with pytest.raises(SystemExit) as exc:
        run("list", "--month", "2026-13")
    assert exc.value.code == 2
    
    
def test_non_numeric_amount_exits_with_error():
    with pytest.raises(SystemExit) as exc:
        run("add", "abc", "food")
    assert exc.value.code == 2
    
    
def test_list_empty_database(capsys):
    run("list")
    assert "No expenses found." in capsys.readouterr().out
    
    
def test_serve_starts_web_app(monkeypatch):
    started = {}
    
    def fake_run(self, host=None, port=None, debug=None, **kwargs):
        started["host"] = host
        started["port"] = port
        
    monkeypatch.setattr("flask.Flask.run", fake_run)
    assert run("serve", "--port", "5055") == 0
    assert started == {"host": "127.0.0.1", "port": 5055}