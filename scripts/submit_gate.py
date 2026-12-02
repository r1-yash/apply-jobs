#!/usr/bin/env python3
"""Auto-submit guardrails. Run before every submit click.

  python3 scripts/submit_gate.py check <job_id>   # exit 0 = OK to click submit, 1 = don't
  python3 scripts/submit_gate.py next             # next job_id to apply to (exit 1 if none / cap hit)
  python3 scripts/submit_gate.py log <job_id>     # append the submission to submissions.log

`check` enforces apply_policy in facts.yaml: auto_submit is true, verdict is
`apply` (only_verdict), the daily cap isn't reached, the job isn't on hold, and
it hasn't been submitted before. "Every field answered from facts" can't be
checked by script: that is the caller's job. daily_submit_cap: null = no cap (see SKILL.md, apply mode).
"""
from __future__ import annotations

import csv
import datetime as dt
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TRACKER = ROOT / "tracker.csv"


def policy() -> dict:
    facts = yaml.safe_load((ROOT / "facts.yaml").read_text())
    return facts.get("apply_policy") or {}


def rows() -> list[dict]:
    with TRACKER.open(newline="") as f:
        return list(csv.DictReader(f))


def log_path(p: dict) -> Path:
    return ROOT / p.get("submission_log", "submissions.log")


def logged(p: dict) -> list[list[str]]:
    lp = log_path(p)
    if not lp.exists():
        return []
    return [l.split("\t") for l in lp.read_text().splitlines() if l.strip()]


def today() -> str:
    return dt.date.today().isoformat()


def submitted_today(p: dict) -> int:
    return sum(1 for l in logged(p) if l[0] == today())


def on_hold(p: dict, r: dict) -> str | None:
    hold = p.get("hold") or {}
    if r["job_id"] in (hold.get("job_ids") or []):
        return f"job {r['job_id']} is in apply_policy.hold.job_ids"
    if r["company"] in (hold.get("companies") or []):
        return f"company {r['company']} is in apply_policy.hold.companies"
    return None


def problems(p: dict, r: dict | None, job_id: str) -> list[str]:
    out = []
    if p.get("auto_submit") is not True:
        out.append("apply_policy.auto_submit is not true")
    if r is None:
        return out + [f"{job_id} not in tracker.csv"]
    want = p.get("only_verdict", "apply")
    if r["verdict"] != want:
        out.append(f"verdict is {r['verdict']!r}, need {want!r}")
    if r["status"] not in ("prepared", "filled"):
        out.append(f"status is {r['status']!r}, need prepared/filled")
    cap = p.get("daily_submit_cap")
    n = submitted_today(p)
    if cap is not None and n >= int(cap):
        out.append(f"daily cap reached ({n}/{cap} today)")
    if any(l[1] == job_id for l in logged(p) if len(l) > 1):
        out.append("already in submissions.log")
    h = on_hold(p, r)
    if h:
        out.append(h)
    return out


def find(job_id: str) -> dict | None:
    return next((r for r in rows() if r["job_id"] == job_id), None)


def cmd_check(job_id: str) -> int:
    p = policy()
    errs = problems(p, find(job_id), job_id)
    for e in errs:
        print(f"BLOCK: {e}")
    if not errs:
        print(f"OK: {job_id} may be submitted ({submitted_today(p)} today, cap {p.get('daily_submit_cap') or 'none'})")
    return 1 if errs else 0


def cmd_next() -> int:
    p = policy()
    cands = [r for r in rows() if not problems(p, r, r["job_id"])]
    # Prefer already-prepared/filled work, then highest fit.
    cands.sort(key=lambda r: (r["status"] != "filled", -int(r["fit_score"] or 0)))
    if not cands:
        print(f"NONE: no eligible job ({submitted_today(p)} today, cap {p.get('daily_submit_cap') or 'none'})")
        return 1
    r = cands[0]
    print(f"{r['job_id']}\t{r['status']}\t{r['fit_score']}\t{r['company']}\t{r['title']}")
    return 0


def cmd_log(job_id: str) -> int:
    p = policy()
    r = find(job_id)
    if r is None:
        print(f"{job_id} not in tracker.csv")
        return 1
    if any(l[1] == job_id for l in logged(p) if len(l) > 1):
        print("already logged")
        return 0
    with log_path(p).open("a") as f:
        f.write("\t".join([today(), job_id, r["company"], r["title"], r["url"]]) + "\n")
    print(f"logged {job_id}")
    return 0


def main() -> int:
    a = sys.argv[1:]
    if a[:1] == ["check"] and len(a) == 2:
        return cmd_check(a[1])
    if a[:1] == ["next"] and len(a) == 1:
        return cmd_next()
    if a[:1] == ["log"] and len(a) == 2:
        return cmd_log(a[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
