# Job Search Dashboard

A generated HTML dashboard for tracking job applications from the [job-search-skill](https://github.com/pedrambuilds/job-search-skill) Claude skills.

## Features

- Summary stats by status (found / ready / sent / interview / offer / no)
- Skills cloud — click any skill to filter the table
- Filter by status, search by company / title / skill
- Sortable columns
- Dark-theme, no dependencies

## Quickstart

```bash
# 1. Generate dashboard from sample data
python3 generate.py

# 2. Open in browser
open dashboard.html          # macOS
xdg-open dashboard.html      # Linux
```

## Sync from your Claude job tracker

After using `/job-track` in Claude Code to log applications:

```bash
bash update.sh
# or:
python3 generate.py --sync
```

This copies `~/.claude/job-search/jobs.csv` → `data/jobs.csv` and regenerates `dashboard.html`.

## CSV format

`data/jobs.csv` uses the same columns as the job-track skill, plus a `skills` column:

| column | example |
|--------|---------|
| id | 1 |
| company | Stripe |
| title | Senior Software Engineer |
| location | Remote |
| url | https://stripe.com/jobs/1 |
| score | 92 |
| found | 2026-12-01 |
| status | interview |
| sent | 2026-12-05 |
| **skills** | **Python,Go,PostgreSQL** |
| next | /job-prep then /job-mock |
| note | Phone screen went well |

Add skills as a comma-separated list when logging applications with `/job-track`.

#commit 1 testing the rollback 
