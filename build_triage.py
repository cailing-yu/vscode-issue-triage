import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_csv(relative_path):
    path = ROOT / relative_path
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


issues = read_csv("data/vscode_issues.csv")
rules = read_csv("config/routing_rules.csv")

db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys = ON")
db.executescript("""
    CREATE TABLE issues (
        issue_number INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        state TEXT NOT NULL CHECK (state IN ('open', 'closed')),
        state_reason TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        closed_at TEXT,
        issue_url TEXT NOT NULL,
        fetched_at_utc TEXT NOT NULL
    );

    CREATE TABLE issue_labels (
        issue_number INTEGER REFERENCES issues(issue_number),
        label TEXT NOT NULL,
        PRIMARY KEY (issue_number, label)
    );

    CREATE TABLE routing_rules (
        label TEXT PRIMARY KEY,
        queue TEXT NOT NULL,
        priority INTEGER NOT NULL
    );

    CREATE VIEW routed_issues AS
    SELECT issues.*,
           COALESCE((
               SELECT rules.queue
               FROM issue_labels AS labels
               JOIN routing_rules AS rules ON rules.label = labels.label
               WHERE labels.issue_number = issues.issue_number
               ORDER BY rules.priority, rules.label
               LIMIT 1
           ), 'Manual Review') AS queue
    FROM issues;
""")

with db:
    db.executemany("""
        INSERT INTO issues VALUES (
            :issue_number, :title, :state, NULLIF(:state_reason, ''),
            :created_at, :updated_at, NULLIF(:closed_at, ''),
            :issue_url, :fetched_at_utc
        )
    """, issues)

    db.executemany(
        "INSERT INTO issue_labels VALUES (?, ?)",
        (
            (issue["issue_number"], label)
            for issue in issues
            for label in sorted(set(json.loads(issue["labels_json"])))
        ),
    )

    db.executemany(
        "INSERT INTO routing_rules VALUES (?, ?, ?)",
        ((rule["label"], rule["queue"], int(rule["priority"])) for rule in rules),
    )

summary = db.execute("""
    SELECT queue, COUNT(*) AS total,
           SUM(CASE WHEN state = 'open' THEN 1 ELSE 0 END) AS open_count
    FROM routed_issues
    GROUP BY queue
    ORDER BY queue
""").fetchall()

output = ROOT / "data/triage.sqlite"
with sqlite3.connect(output) as destination:
    db.backup(destination)
db.close()

print(f"Saved {len(issues)} issues to {output.name}")
print(f"{'Queue':<22} {'Total':>5} {'Open':>5}")
for queue, total, open_count in summary:
    print(f"{queue:<22} {total:>5} {open_count:>5}")