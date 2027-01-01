#!/usr/bin/env python3
"""Render the public contribution pulse from GitHub's contribution calendar."""
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from html import escape

OWNER = "mishafhasan"
OUT = Path(__file__).resolve().parents[1] / "assets" / "daily-activity.svg"
QUERY = """query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""

def fetch_days():
    now = datetime.now(timezone.utc)
    first = (now - timedelta(days=27)).replace(hour=0, minute=0, second=0, microsecond=0)
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query":QUERY, "variables":{"login":OWNER,"from":first.isoformat(),"to":now.isoformat()}}).encode(),
        headers={"Authorization":"Bearer " + os.environ["GH_TOKEN"], "Content-Type":"application/json", "User-Agent":"mishafhasan-profile-pulse"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise RuntimeError("GitHub contribution query failed: " + str(payload.get("errors", "missing user")))
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    calendar = {d["date"]:d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    days = [(first + timedelta(days=i)).date().isoformat() for i in range(28)]
    if any(day not in calendar for day in days):
        raise RuntimeError("GitHub returned an incomplete contribution calendar; retaining previous image.")
    return [(d, calendar[d]) for d in days]

def render(days):
    has_data = bool(days)
    values = [n for _,n in days] if has_data else []
    peak = max(values + [1])
    today = str(values[-1]) if has_data else "—"
    week = str(sum(values[-7:])) if has_data else "—"
    total = str(sum(values)) if has_data else "—"
    date = days[-1][0] if has_data else "Awaiting first refresh"
    bars = []
    for i in range(28):
        x = 40 + i*36.5
        value = values[i] if has_data else 0
        h = max(5, round(52 * value / peak))
        fill = "#a8cf77" if value else "#394637"
        title = f"{days[i][0]}: {value} contributions" if has_data else "Not yet loaded"
        bars.append(f'<g><title>{escape(title)}</title><rect x="{x:.1f}" y="{204-h}" width="25" height="{h}" rx="3" fill="{fill}" opacity="{1 if i == 27 else .75}"/></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="262" viewBox="0 0 1100 262" role="img" aria-labelledby="title desc">
<title id="title">Daily contribution pulse</title>
<desc id="desc">{"GitHub contribution calendar: today's count "+today+", seven-day total "+week+", 28-day total "+total if has_data else "Contribution data will appear after the first successful daily refresh."}</desc>
<defs>
 <linearGradient id="panel" x1="0" x2="1"><stop stop-color="#111715"/><stop offset="1" stop-color="#273424"/></linearGradient>
 <linearGradient id="sweep"><stop stop-color="#d8f9ad" stop-opacity="0"/><stop offset=".5" stop-color="#d8f9ad" stop-opacity=".42"/><stop offset="1" stop-color="#d8f9ad" stop-opacity="0"/></linearGradient>
 <clipPath id="chart"><rect x="40" y="150" width="1018" height="57" rx="3"/></clipPath>
 <style>
 .signal{{animation:pulse 2.6s ease-in-out infinite}}
 .scan{{animation:scan 6.5s ease-in-out infinite}}
 @keyframes pulse{{0%,100%{{opacity:.45}}50%{{opacity:1}}}}
 @keyframes scan{{0%{{transform:translateX(0);opacity:0}}15%,80%{{opacity:1}}100%{{transform:translateX(1040px);opacity:0}}}}
 @media(prefers-reduced-motion:reduce){{.signal,.scan{{animation:none}}.scan{{display:none}}}}
 </style>
</defs>
<rect width="1100" height="262" rx="16" fill="url(#panel)"/>
<rect x=".5" y=".5" width="1099" height="261" rx="15.5" fill="none" stroke="#b9d18a" stroke-opacity=".3"/>
<g font-family="Arial,Helvetica,sans-serif">
 <circle class="signal" cx="46" cy="35" r="10" fill="#c6eb8f" opacity=".22"/><circle cx="46" cy="35" r="4" fill="#c6eb8f"/>
 <text x="65" y="41" font-size="21" font-weight="700" fill="#f4f7ed">Daily activity pulse</text>
 <text x="1058" y="40" font-size="15" fill="#a9b49d" text-anchor="end">{escape(date)}</text>
 <text x="40" y="80" font-size="13" fill="#b9d18a" letter-spacing="2">TODAY</text>
 <text x="40" y="126" font-size="42" font-weight="700" fill="#f4f7ed">{today}</text>
 <text x="393" y="80" font-size="13" fill="#b9d18a" letter-spacing="2">LAST 7 DAYS</text>
 <text x="393" y="126" font-size="42" font-weight="700" fill="#f4f7ed">{week}</text>
 <text x="746" y="80" font-size="13" fill="#b9d18a" letter-spacing="2">LAST 28 DAYS</text>
 <text x="746" y="126" font-size="42" font-weight="700" fill="#f4f7ed">{total}</text>
 <path d="M40 204H1058" stroke="#758565" stroke-opacity=".45"/>
 {"".join(bars)}
 <g clip-path="url(#chart)"><rect class="scan" x="-75" y="150" width="110" height="57" fill="url(#sweep)"/></g>
 <text x="40" y="238" font-size="15" fill="#a9b49d">{"28-day contribution history · refreshed daily (UTC)" if has_data else "Contribution history · waiting for first automated refresh"}</text>
 <text x="1058" y="238" font-size="15" fill="#a9b49d" text-anchor="end">{"Most recent day →" if has_data else "GitHub contribution calendar"}</text>
</g>
</svg>
"""

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(render(fetch_days()), encoding="utf-8")
