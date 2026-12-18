#!/usr/bin/env python3
"""Generate dashboard.html from data/jobs.csv (or ~/.claude/job-search/jobs.csv).

  python3 generate.py                     # reads data/jobs.csv → dashboard.html
  python3 generate.py --sync              # copies ~/.claude/job-search/jobs.csv first
  python3 generate.py --out my.html       # custom output file
"""
import argparse
import csv
import json
import os
import shutil
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV = os.path.join(HERE, "data", "jobs.csv")
CLAUDE_CSV = os.path.expanduser("~/.claude/job-search/jobs.csv")
DEFAULT_OUT = os.path.join(HERE, "dashboard.html")

STATUS_ORDER = ["found", "ready", "sent", "interview", "offer", "no"]


def load(path):
    if not os.path.exists(path):
        sys.exit(f"CSV not found: {path}")
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r.setdefault("skills", "")
        r.setdefault("score", "")
        r.setdefault("sent", "")
        r.setdefault("note", "")
        r.setdefault("location", "")
    return rows


def build_stats(rows):
    counts = {s: 0 for s in STATUS_ORDER}
    for r in rows:
        s = r.get("status", "found")
        counts[s] = counts.get(s, 0) + 1
    all_skills = {}
    for r in rows:
        for sk in [s.strip() for s in r.get("skills", "").split(",") if s.strip()]:
            all_skills[sk] = all_skills.get(sk, 0) + 1
    top_skills = sorted(all_skills.items(), key=lambda x: -x[1])[:12]
    return counts, top_skills


def render(rows, out_path):
    counts, top_skills = build_stats(rows)
    rows_json = json.dumps(rows, ensure_ascii=False)
    counts_json = json.dumps(counts)
    skills_json = json.dumps(top_skills)
    generated = date.today().isoformat()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Job Search Dashboard</title>
<style>
  *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
  :root{{
    --bg:#0f1117;--surface:#1a1d27;--surface2:#22263a;--border:#2e3350;
    --text:#e2e8f0;--muted:#8892a4;--accent:#6366f1;--accent2:#818cf8;
    --found:#374151;--found-t:#9ca3af;
    --ready:#1e3a5f;--ready-t:#60a5fa;
    --sent:#1a3a4a;--sent-t:#38bdf8;
    --interview:#2d1b69;--interview-t:#a78bfa;
    --offer:#14532d;--offer-t:#4ade80;
    --no:#3b1c1c;--no-t:#f87171;
  }}
  body{{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:14px;line-height:1.5}}
  a{{color:var(--accent2);text-decoration:none}}
  a:hover{{text-decoration:underline}}

  header{{padding:24px 32px 0;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}}
  .logo{{font-size:20px;font-weight:700;letter-spacing:-.5px}}
  .logo span{{color:var(--accent2)}}
  .generated{{color:var(--muted);font-size:12px}}

  .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px;padding:24px 32px}}
  .stat{{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px;text-align:center}}
  .stat-num{{font-size:28px;font-weight:700;line-height:1}}
  .stat-label{{color:var(--muted);font-size:12px;margin-top:4px;text-transform:uppercase;letter-spacing:.5px}}

  .section{{padding:0 32px 32px}}
  .section-title{{font-size:13px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.8px;margin-bottom:12px}}

  .skills-cloud{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:32px}}
  .skill-chip{{background:var(--surface2);border:1px solid var(--border);border-radius:20px;padding:4px 12px;font-size:12px;cursor:pointer;transition:all .15s}}
  .skill-chip:hover,.skill-chip.active{{background:var(--accent);border-color:var(--accent);color:#fff}}
  .skill-chip .count{{opacity:.6;font-size:11px;margin-left:4px}}

  .controls{{padding:0 32px 16px;display:flex;flex-wrap:wrap;gap:12px;align-items:center}}
  .filter-group{{display:flex;gap:6px;flex-wrap:wrap}}
  .filter-btn{{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:5px 12px;font-size:12px;cursor:pointer;color:var(--text);transition:all .15s}}
  .filter-btn:hover,.filter-btn.active{{border-color:var(--accent2);color:var(--accent2)}}
  .filter-btn.active{{background:rgba(99,102,241,.1)}}
  .search{{flex:1;min-width:200px;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:6px 12px;font-size:13px;color:var(--text);outline:none}}
  .search:focus{{border-color:var(--accent2)}}

  table{{width:100%;border-collapse:collapse}}
  th{{background:var(--surface);border-bottom:1px solid var(--border);padding:10px 14px;text-align:left;font-size:12px;color:var(--muted);font-weight:600;text-transform:uppercase;letter-spacing:.5px;position:sticky;top:0;z-index:1}}
  th.sortable{{cursor:pointer;user-select:none}}
  th.sortable:hover{{color:var(--text)}}
  td{{padding:12px 14px;border-bottom:1px solid rgba(46,51,80,.5);vertical-align:top}}
  tr:hover td{{background:var(--surface)}}

  .badge{{display:inline-flex;align-items:center;border-radius:6px;padding:3px 8px;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.4px}}
  .badge-found{{background:var(--found);color:var(--found-t)}}
  .badge-ready{{background:var(--ready);color:var(--ready-t)}}
  .badge-sent{{background:var(--sent);color:var(--sent-t)}}
  .badge-interview{{background:var(--interview);color:var(--interview-t)}}
  .badge-offer{{background:var(--offer);color:var(--offer-t)}}
  .badge-no{{background:var(--no);color:var(--no-t)}}

  .company{{font-weight:600;font-size:14px}}
  .title{{color:var(--muted);font-size:13px;margin-top:2px}}
  .location{{color:var(--muted);font-size:12px}}
  .score{{font-weight:700;font-size:16px}}
  .score.high{{color:#4ade80}}
  .score.mid{{color:#fbbf24}}
  .score.low{{color:#f87171}}

  .skill-tags{{display:flex;flex-wrap:wrap;gap:4px;max-width:280px}}
  .skill-tag{{background:var(--surface2);border:1px solid var(--border);border-radius:4px;padding:2px 7px;font-size:11px;color:var(--muted);cursor:pointer;transition:all .15s}}
  .skill-tag:hover,.skill-tag.hl{{background:rgba(99,102,241,.2);border-color:var(--accent2);color:var(--accent2)}}

  .note-cell{{max-width:220px;color:var(--muted);font-size:12px;line-height:1.4}}
  .date-cell{{color:var(--muted);font-size:12px;white-space:nowrap}}

  .empty{{padding:60px;text-align:center;color:var(--muted)}}
  .count-info{{color:var(--muted);font-size:12px;padding:0 32px 8px}}

  @media(max-width:800px){{
    .stats{{padding:16px}}.controls,.section{{padding-left:16px;padding-right:16px}}
    header{{padding:16px 16px 0}}
  }}
</style>
</head>
<body>

<header>
  <div class="logo">Job Search <span>Dashboard</span></div>
  <div class="generated">Generated {generated}</div>
</header>

<div class="stats" id="stats"></div>

<div class="section">
  <div class="section-title">Top Skills Across Applications</div>
  <div class="skills-cloud" id="skills-cloud"></div>
</div>

<div class="controls">
  <div class="filter-group" id="status-filters"></div>
  <input class="search" type="search" id="search" placeholder="Search company, title, skill…">
</div>
<div class="count-info" id="count-info"></div>

<div class="section" style="padding-top:0;overflow-x:auto">
  <table>
    <thead>
      <tr>
        <th class="sortable" data-col="company">Company</th>
        <th class="sortable" data-col="status">Status</th>
        <th class="sortable" data-col="score">Score</th>
        <th>Skills</th>
        <th class="sortable" data-col="found">Found</th>
        <th class="sortable" data-col="sent">Sent</th>
        <th>Note</th>
      </tr>
    </thead>
    <tbody id="tbody"></tbody>
  </table>
  <div class="empty" id="empty" style="display:none">No applications match your filters.</div>
</div>

<script>
const ROWS = {rows_json};
const STATUS_ORDER = {json.dumps(STATUS_ORDER)};

const statDefs = [
  {{key:'found',  label:'Found',     color:'#9ca3af'}},
  {{key:'ready',  label:'Ready',     color:'#60a5fa'}},
  {{key:'sent',   label:'Sent',      color:'#38bdf8'}},
  {{key:'interview',label:'Interview',color:'#a78bfa'}},
  {{key:'offer',  label:'Offer',     color:'#4ade80'}},
  {{key:'no',     label:'No',        color:'#f87171'}},
];

const counts = {counts_json};
const topSkills = {skills_json};

let activeStatus = 'all';
let activeSkill = null;
let sortCol = 'found';
let sortAsc = false;

// Stats
const statsEl = document.getElementById('stats');
const total = ROWS.length;
statsEl.innerHTML = `<div class="stat"><div class="stat-num">${{total}}</div><div class="stat-label">Total</div></div>` +
  statDefs.map(d => `<div class="stat"><div class="stat-num" style="color:${{d.color}}">${{counts[d.key]||0}}</div><div class="stat-label">${{d.label}}</div></div>`).join('');

// Skills cloud
const cloudEl = document.getElementById('skills-cloud');
cloudEl.innerHTML = topSkills.map(([sk,n]) =>
  `<div class="skill-chip" data-skill="${{sk}}">${{sk}}<span class="count">×${{n}}</span></div>`
).join('');
cloudEl.querySelectorAll('.skill-chip').forEach(el => {{
  el.addEventListener('click', () => {{
    const sk = el.dataset.skill;
    activeSkill = activeSkill === sk ? null : sk;
    cloudEl.querySelectorAll('.skill-chip').forEach(e => e.classList.toggle('active', e.dataset.skill === activeSkill));
    render();
  }});
}});

// Status filters
const filtersEl = document.getElementById('status-filters');
filtersEl.innerHTML = `<button class="filter-btn active" data-s="all">All (${{total}})</button>` +
  statDefs.map(d => `<button class="filter-btn" data-s="${{d.key}}">${{d.label}} (${{counts[d.key]||0}})</button>`).join('');
filtersEl.querySelectorAll('.filter-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    activeStatus = btn.dataset.s;
    filtersEl.querySelectorAll('.filter-btn').forEach(b => b.classList.toggle('active', b.dataset.s === activeStatus));
    render();
  }});
}});

// Search
const searchEl = document.getElementById('search');
searchEl.addEventListener('input', render);

// Sort
document.querySelectorAll('th.sortable').forEach(th => {{
  th.addEventListener('click', () => {{
    if (sortCol === th.dataset.col) sortAsc = !sortAsc;
    else {{ sortCol = th.dataset.col; sortAsc = true; }}
    document.querySelectorAll('th.sortable').forEach(t => t.textContent = t.textContent.replace(/ [▲▼]$/,''));
    th.textContent += ' ' + (sortAsc ? '▲' : '▼');
    render();
  }});
}});

function scoreClass(s) {{
  const n = parseInt(s);
  if (!n) return '';
  if (n >= 85) return 'high';
  if (n >= 70) return 'mid';
  return 'low';
}}

function fmt(d) {{ return d ? d.slice(0,10) : '—'; }}

function render() {{
  const q = searchEl.value.toLowerCase();
  let rows = ROWS.filter(r => {{
    if (activeStatus !== 'all' && r.status !== activeStatus) return false;
    if (activeSkill && !r.skills.toLowerCase().includes(activeSkill.toLowerCase())) return false;
    if (q) {{
      const hay = [r.company, r.title, r.skills, r.location, r.note].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  rows.sort((a,b) => {{
    let av = a[sortCol]||'', bv = b[sortCol]||'';
    if (sortCol === 'score') {{ av = parseInt(av)||0; bv = parseInt(bv)||0; }}
    else if (sortCol === 'status') {{ av = STATUS_ORDER.indexOf(av); bv = STATUS_ORDER.indexOf(bv); }}
    if (av < bv) return sortAsc ? -1 : 1;
    if (av > bv) return sortAsc ? 1 : -1;
    return 0;
  }});

  const tbody = document.getElementById('tbody');
  const empty = document.getElementById('empty');
  document.getElementById('count-info').textContent = `Showing ${{rows.length}} of ${{total}} applications`;

  if (!rows.length) {{ tbody.innerHTML=''; empty.style.display='block'; return; }}
  empty.style.display = 'none';

  tbody.innerHTML = rows.map(r => {{
    const skills = r.skills ? r.skills.split(',').map(s => s.trim()).filter(Boolean) : [];
    const skillTags = skills.map(sk =>
      `<span class="skill-tag${{sk===activeSkill?' hl':''}}" onclick="filterSkill('${{sk.replace(/'/,"\\'")}}')">` + escHtml(sk) + `</span>`
    ).join('');
    const sc = scoreClass(r.score);
    return `<tr>
      <td>
        <div class="company">${{r.url ? `<a href="${{r.url}}" target="_blank">${{escHtml(r.company)}}</a>` : escHtml(r.company)}}</div>
        <div class="title">${{escHtml(r.title)}}</div>
        ${{r.location ? `<div class="location">📍 ${{escHtml(r.location)}}</div>` : ''}}
      </td>
      <td><span class="badge badge-${{r.status}}">${{r.status}}</span></td>
      <td><span class="score ${{sc}}">${{r.score||'—'}}</span></td>
      <td><div class="skill-tags">${{skillTags}}</div></td>
      <td class="date-cell">${{fmt(r.found)}}</td>
      <td class="date-cell">${{fmt(r.sent)}}</td>
      <td class="note-cell">${{escHtml(r.note)}}</td>
    </tr>`;
  }}).join('');
}}

function filterSkill(sk) {{
  activeSkill = activeSkill === sk ? null : sk;
  document.querySelectorAll('.skill-chip').forEach(e => e.classList.toggle('active', e.dataset.skill === activeSkill));
  document.querySelectorAll('.skill-tag').forEach(e => e.classList.toggle('hl', e.textContent.trim() === activeSkill));
  render();
}}

function escHtml(s) {{
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

render();
</script>
</body>
</html>"""

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Dashboard written → {out_path}  ({len(rows)} applications)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sync", action="store_true", help=f"copy {CLAUDE_CSV} → data/jobs.csv first")
    ap.add_argument("--csv", default=DEFAULT_CSV, help="path to jobs.csv")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output HTML file")
    a = ap.parse_args()

    if a.sync:
        if not os.path.exists(CLAUDE_CSV):
            sys.exit(f"No tracker found at {CLAUDE_CSV}. Run /job-track first.")
        os.makedirs(os.path.dirname(DEFAULT_CSV), exist_ok=True)
        shutil.copy2(CLAUDE_CSV, DEFAULT_CSV)
        print(f"Synced {CLAUDE_CSV} → {DEFAULT_CSV}")

    rows = load(a.csv)
    render(rows, a.out)


if __name__ == "__main__":
    main()
