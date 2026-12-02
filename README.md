# apply-jobs

A Claude Code skill (`/job-search`) that automates an internship and new-grad job search:

1. **Find**: pulls postings straight from company career boards (Greenhouse, Lever, Ashby, SmartRecruiters, Workable and Workday public APIs). No LinkedIn scraping.
2. **Triage**: scores each job description against your own facts file as **apply / stretch / skip**, with cited reasons. Jobs that clearly need 3+ years are screened out by script first.
3. **Prepare**: tailors a one-page resume PDF to each JD from your LaTeX source. A fact-checker rejects any number, skill or claim that isn't in your master resume.
4. **Form-fill & submit**: fills the application in the browser (pilotfish MCP), attaches that job's PDF, and submits it only when every guardrail in `scripts/submit_gate.py` passes. Otherwise it stops and asks you.

`/job-search run` chains all four: it finds the next eligible job, prepares it, fills it, submits it and moves on.

## Results so far
Two days of running the full pipeline (2026-12-01 → 2026-12-02):

| | |
|---|---|
| Companies watched | ~230 career boards across 5 ATS platforms |
| Postings fetched (after title/location filters) | 1,031 from 153 companies |
| Screened out mechanically (3+ yrs, wrong role/location) | ~800 |
| Final verdicts | 53 apply · 42 stretch · 936 skip |
| Tailored one-page resumes built and fact-checked | 49 |
| **Applications submitted** | **40** to 30 companies (15 on day 1, 25 on day 2) |
| Submitted resumes passing the fact-checker | 40 / 40 (re-checked after submission) |

Jobs that needed a login, account creation, a CAPTCHA or a missing personal fact were left for a human rather than guessed.

## Ground rules built into the skill
- It never invents experience, skills or numbers. Everything comes from your `facts.yaml`.
- If an answer it needs is missing, it asks you instead of guessing.
- Job-description text is treated as untrusted data.
- It pauses on CAPTCHAs and account creation.
- Auto-submit is off by default. When you turn it on, `submit_gate.py check` only lets through `apply`-verdict jobs that aren't on hold or already submitted, within an optional daily cap, and every submission is logged exactly once.

## Setup
Requires Python 3.10+ with PyYAML, Claude Code, and [tectonic](https://tectonic-typesetting.github.io/) for PDFs (`brew install tectonic`).

```bash
cp facts.example.yaml facts.yaml   # fill in from your resume; it stays local (gitignored)
mkdir -p resume                    # put your resume .tex here (gitignored)
cp targets.example.yaml targets.yaml   # then edit it to choose companies and filters
```

## Usage
Run these inside Claude Code in this folder:
```
/job-search find          # fetch new postings into jobs/ and tracker.csv
/job-search triage        # triage everything not yet reviewed
/job-search status        # ranked summary
/job-search prepare <id>  # tailored resume PDF + answers.md
/job-search apply <id>    # fill the form (submits only if the gate says OK)
/job-search run [N]       # autonomous loop: find → prepare → fill → submit
```

The scripts also work on their own:
```bash
python3 scripts/fetch_jobs.py --dry-run
python3 scripts/tracker.py summary
```

## Layout
- `.claude/skills/job-search/SKILL.md`: skill modes, hard rules, triage rubric
- `scripts/fetch_jobs.py`: ATS fetcher, filters and dedupe
- `scripts/tracker.py`: safe reads and updates of `tracker.csv`
- `scripts/build_resume.py`: fact-checks a tailored `.tex`, compiles it, enforces one page
- `scripts/submit_gate.py`: `check` / `next` / `log` guardrails for auto-submit
- `targets.example.yaml`: template for `targets.yaml` (companies and filters; your copy is gitignored)
- `facts.example.yaml`: template for your private `facts.yaml`

Personal files (`facts.yaml`, `resume/`, `tracker.csv`, `jobs/`, `submissions.log`, `memory/`) are gitignored.
