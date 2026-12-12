from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datetime import date

from digest import load_tasks, render_digest, summarise


def test_summarise_uses_sample_data_counts():
    summary = summarise(load_tasks("tasks.csv"), date(2026, 12, 12))

    assert summary["Acme Media"] == {
        "total": 3,
        "open": 2,
        "overdue": 1,
        "next_due": "2026-12-11",
        "overdue_titles": ["Deliver edited property photos"],
        "open_titles": ["Deliver edited property photos", "Send final invoice"],
    }
    assert summary["Harbor Realty"]["total"] == 3
    assert summary["Harbor Realty"]["open"] == 2
    assert summary["Harbor Realty"]["overdue"] == 0
    assert summary["Harbor Realty"]["next_due"] == "2026-12-12"
    assert summary["Northwind Studio"]["overdue_titles"] == [
        "Follow up on revision request"
    ]


def test_render_digest_matches_expected_lines():
    summary = summarise(load_tasks("tasks.csv"), date(2026, 12, 12))

    digest = render_digest(summary, date(2026, 12, 12))

    assert "Client status digest as of 2026-12-12" in digest
    assert "Acme Media: 2 open of 3 total, 1 overdue, next due 2026-12-11" in digest
    assert "  OVERDUE: Deliver edited property photos" in digest
    assert "Harbor Realty: 2 open of 3 total, 0 overdue, next due 2026-12-12" in digest
    assert "Northwind Studio: 2 open of 2 total, 1 overdue, next due 2026-12-09" in digest


def test_completed_counts_as_closed_like_done():
    from datetime import date
    rows = [
        {"client": "Acme", "title": "A", "status": "completed",
         "due_date": "2026-10-20", "owner": "Bassam"},
        {"client": "Acme", "title": "B", "status": "Done",
         "due_date": "2026-10-20", "owner": "Bassam"},
        {"client": "Acme", "title": "C", "status": "open",
         "due_date": "2026-10-27", "owner": "Bassam"},
    ]
    summary = summarise(rows, date(2026, 10, 28))
    assert summary["Acme"]["total"] == 3
    assert summary["Acme"]["open"] == 1
    assert summary["Acme"]["open_titles"] == ["C"]


from digest import is_closed, parse_date


def test_no_open_tasks_has_no_next_due():
    rows = [{"client": "Acme", "title": "Done thing", "status": "closed",
             "due_date": "2026-10-20", "owner": "Bassam"}]
    summary = summarise(rows, date(2026, 10, 28))
    assert summary["Acme"]["open"] == 0
    assert summary["Acme"]["next_due"] is None
    assert "next due —" in render_digest(summary, date(2026, 12, 12))


def test_blank_due_date_is_open_but_never_overdue():
    rows = [{"client": "Acme", "title": "No date", "status": "open",
             "due_date": "", "owner": "Bassam"}]
    summary = summarise(rows, date(2026, 10, 28))
    assert summary["Acme"]["open"] == 1
    assert summary["Acme"]["overdue"] == 0
    assert parse_date("") is None
    assert parse_date(None) is None
    assert is_closed(" Complete ") and not is_closed("in progress")


def test_malformed_input_is_clear_error(tmp_path, capsys):
    import pytest
    from digest import main
    bad = tmp_path / "bad.csv"
    bad.write_text("id,client\n1,Acme\n", encoding="utf-8")
    assert main(["digest.py", str(bad)]) == 1
    assert "missing CSV columns" in capsys.readouterr().err
    assert main(["digest.py", "tasks.csv", "bogus"]) == 1
    with pytest.raises(ValueError):
        parse_date("2026-02-30")
