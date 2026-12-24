import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

API_URL = (
    "https://api.github.com/repos/microsoft/vscode/issues"
    "?state=all&sort=created&direction=desc&per_page=100"
)
TARGET_COUNT = 300
OUTPUT = Path("data/vscode_issues.csv")

fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
rows = {}
url = API_URL

while url and len(rows) < TARGET_COUNT:
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "vscode-issue-triage-portfolio",
    })

    with urlopen(request, timeout=30) as response:
        issues = json.load(response)
        links = response.headers.get("Link", "")

    for issue in issues:
        if "pull_request" in issue:
            continue

        number = issue["number"]
        rows[number] = {
            "issue_number": number,
            "title": issue["title"],
            "state": issue["state"],
            "state_reason": issue.get("state_reason"),
            "created_at": issue["created_at"],
            "updated_at": issue["updated_at"],
            "closed_at": issue["closed_at"],
            "labels_json": json.dumps(
                sorted(label["name"] for label in issue["labels"]),
                ensure_ascii=False,
            ),
            "issue_url": issue["html_url"],
            "fetched_at_utc": fetched_at,
        }
        if len(rows) == TARGET_COUNT:
            break

    url = next(
        (link.split(";")[0].strip().strip("<>")
         for link in links.split(",") if 'rel="next"' in link),
        None,
    )

if len(rows) < TARGET_COUNT:
    raise SystemExit(f"Expected {TARGET_COUNT} issues, received {len(rows)}.")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with OUTPUT.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=list(next(iter(rows.values()))))
    writer.writeheader()
    writer.writerows(rows.values())

counts = Counter(row["state"] for row in rows.values())
print(f"Saved {len(rows)} unique issues to {OUTPUT}")
print(f"Open: {counts['open']} | Closed: {counts['closed']}")
