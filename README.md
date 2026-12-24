# VS Code Issue Triage & Reporting

A portfolio project that uses public issues from the `microsoft/vscode` GitHub
repository to demonstrate configurable issue routing, SQL validation, and Excel
reporting. The routing queues and rules were designed for this project.

## How it works

1. `fetch_issues.py` retrieves 300 recent public issues through the GitHub REST API,
   skips pull requests, and saves issue metadata to a CSV.
2. `build_triage.py` imports the issues, their labels, and the routing rules into
   SQLite. Edit `config/routing_rules.csv` to change how labels map to queues.
3. A SQL view assigns each issue to one queue. When several labels match, the
   rule with the lowest priority number wins. Ties are resolved by label name.
   Issues without a matching rule go to **Manual Review**.
4. The Excel report summarizes open and closed issues by queue and charts the
   open backlog in the sample.

## Results from the demo snapshot

| Queue | Total | Open | Closed |
|---|---:|---:|---:|
| Manual Review | 268 | 219 | 49 |
| Agent Experience | 13 | 9 | 4 |
| Source Control | 9 | 8 | 1 |
| Browser Integration | 10 | 7 | 3 |
| **Total** | **300** | **243** | **57** |

Of the 243 open issues in the snapshot, 24 matched a routing rule and 219 went
to Manual Review. Across all 300 issues, 168 had no labels. These counts
describe the sampled issues.

![Horizontal bar chart of open issues by queue: Manual Review 219, Agent Experience 9, Source Control 8, and Browser Integration 7.](images/open-issues-by-queue.png)

[Download the Excel report (.xlsx)](https://github.com/cailing-yu/vscode-issue-triage/raw/refs/heads/main/vscode_triage_report.xlsx)

## How I verified the routing

[Issue #354701](https://github.com/microsoft/vscode/issues/354701) initially
routed to Browser Integration. In a SQLite transaction, I changed the
`browser-integration` rule to route to Agent Experience and queried the same
issue again. It moved to Agent Experience, and that queue grew from 13 to 23
issues, with its open count increasing from 9 to 16. After rolling back the
transaction, I verified that the issue returned to Browser Integration.

## Run locally

From the repository root, run:

```bash
python3 fetch_issues.py
python3 build_triage.py
```

The scripts use the Python standard library. The first command fetches a fresh
snapshot, so the counts you see may differ from the demo results. To reproduce
the demo, run only `python3 build_triage.py` using the included
`data/vscode_issues.csv` and the default routing rules. The script builds
`data/triage.sqlite` and prints the queue totals.

Data source: [Microsoft VS Code public issues](https://github.com/microsoft/vscode/issues).