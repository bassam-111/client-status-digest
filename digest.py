"""Client status digest: group operations tasks by client.

Reads tasks.csv, groups open tasks per client, and reports:
- total / open / overdue tasks per client
- next follow-up due
- a short plain-text digest per client, ready to paste into an update email

No external services, no invented client data: the bundled tasks.csv is
sample data only. Replace it with your own export keeping the same columns.
"""
import csv
import sys
from collections import defaultdict
from datetime import date


def parse_date(value):
    """Return a date, None for blank, ValueError for malformed input."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"invalid date {value!r} (expected YYYY-MM-DD)") from None


REQUIRED_COLUMNS = {"id", "client", "title", "status", "due_date", "owner"}


def load_tasks(path):
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing CSV columns: {', '.join(sorted(missing))}")
        return [row for row in reader
                if any((v or "").strip() for v in row.values())]


# Statuses that mean a task is finished, in any spelling the CSV uses.
CLOSED_STATUSES = {"done", "completed", "complete", "closed"}


def is_closed(status):
    return (status or "").strip().lower() in CLOSED_STATUSES


def summarise(tasks, today):
    clients = defaultdict(list)
    for task in tasks:
        clients[(task.get("client") or "Unknown").strip() or "Unknown"].append(task)

    summary = {}
    for client, rows in clients.items():
        open_rows = [r for r in rows if not is_closed(r.get("status"))]
        overdue = [
            r for r in open_rows
            if (due := parse_date(r.get("due_date"))) and due < today
        ]
        due_dates = [parse_date(r.get("due_date")) for r in open_rows]
        due_dates = [d for d in due_dates if d]
        summary[client] = {
            "total": len(rows),
            "open": len(open_rows),
            "overdue": len(overdue),
            "next_due": min(due_dates).isoformat() if due_dates else None,
            "overdue_titles": [r.get("title") or "" for r in overdue],
            "open_titles": [r.get("title") or "" for r in open_rows],
        }
    return summary


def render_digest(summary, today):
    lines = [f"Client status digest as of {today.isoformat()}", ""]
    if not summary:
        lines.append("No tasks found.")
    for client in sorted(summary):
        s = summary[client]
        lines.append(
            f"{client}: {s['open']} open of {s['total']} total, "
            f"{s['overdue']} overdue, next due {s['next_due'] or '—'}"
        )
        for title in s["overdue_titles"]:
            lines.append(f"  OVERDUE: {title}")
    return "\n".join(lines)


def main(argv):
    path = argv[1] if len(argv) > 1 else "tasks.csv"
    try:
        today = parse_date(argv[2]) if len(argv) > 2 else date.today()
        if today is None:
            raise ValueError("date must be YYYY-MM-DD")
        summary = summarise(load_tasks(path), today)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(render_digest(summary, today))
    print()
    for client in sorted(summary):
        s = summary[client]
        print(f"{client}: open={s['open']} overdue={s['overdue']} next_due={s['next_due']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
