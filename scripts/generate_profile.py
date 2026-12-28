"""Generate local profile SVGs from GitHub's public repository and calendar data."""

import argparse
import calendar
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

USER = "BRINDAU16"
ROOT = Path(__file__).resolve().parents[1]
COLORS = ("#45d597", "#2daa78", "#75b494", "#9cbea9", "#387c61", "#597c6b")


def request_json(url, token, payload=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "emerald-dev-space"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    with urlopen(Request(url, data=data, headers=headers), timeout=45) as response:
        return json.load(response)


def fetch_data(token):
    if not token:
        raise RuntimeError("Set GH_TOKEN to a GitHub token for the GraphQL calendar.")
    query = """
      query($login: String!) {
        user(login: $login) {
          contributionsCollection {
            contributionCalendar {
              totalContributions
              weeks { contributionDays { date contributionCount } }
            }
          }
        }
      }
    """
    result = request_json("https://api.github.com/graphql", token,
                          {"query": query, "variables": {"login": USER}})
    if result.get("errors") or not result.get("data", {}).get("user"):
        raise RuntimeError("GitHub GraphQL calendar request failed.")
    cal = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [day for week in cal["weeks"] for day in week["contributionDays"]]
    repos = []
    page = 1
    while True:
        batch = request_json(
            f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}", token)
        repos.extend(repo for repo in batch if not repo["private"])
        if len(batch) < 100:
            break
        page += 1
    languages = {}
    for repo in repos:
        if repo["fork"] or repo["name"] == USER:
            continue
        sizes = request_json(repo["languages_url"], token)
        for name, size in sizes.items():
            languages[name] = languages.get(name, 0) + size
    return {
        "days": days,
        "repositories": len(repos),
        "stars": sum(repo["stargazers_count"] for repo in repos if not repo["fork"]),
        "languages": languages,
    }


def label(x, y, value, size=15, color="#dcebe1", weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def card(title, description, height, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="520" height="{height}" '
            f'viewBox="0 0 520 {height}" role="img" aria-labelledby="title desc">\n'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>\n'
            f'<rect x="1" y="1" width="518" height="{height - 2}" rx="12" '
            'fill="#101917" stroke="#365b48"/>\n'
            '<g font-family="Arial, Helvetica, sans-serif">\n'
            + "\n".join(content) + "\n</g></svg>\n")


def heading(text):
    return [label(24, 32, text, 18, "#a4bcae", 600),
            '<path d="M24 43h30" stroke="#45d597" stroke-width="2"/>']


def render(data):
    today = dt.datetime.now(dt.timezone.utc).date()
    days = sorted((dt.date.fromisoformat(d["date"]), int(d["contributionCount"]))
                  for d in data["days"] if dt.date.fromisoformat(d["date"]) <= today)
    if not days or any(count < 0 for _, count in days):
        raise ValueError("Calendar must contain nonnegative daily counts.")
    total = sum(count for _, count in days)
    stats = heading("GitHub overview")
    for x, value, caption in zip((24, 188, 352),
                                  (int(data["repositories"]), int(data["stars"]), total),
                                  ("Public repos", "Stars · non-forks", "Contributions · 1y")):
        stats += [label(x, 88, f"{value:,}", 32, "#45d597", 600),
                  label(x, 113, caption, 15, "#a4bcae")]
    stats_svg = card("GitHub overview", "Public repositories, stars on non-forks, and one-year contributions.", 140, stats)

    sizes = sorted(((name, int(size)) for name, size in data["languages"].items() if int(size) > 0),
                   key=lambda item: (-item[1], item[0]))
    all_bytes = sum(size for _, size in sizes)
    langs = heading("Top languages")
    if not sizes:
        langs.append(label(24, 80, "No language data available.", 16))
    for i, (name, size) in enumerate(sizes[:6]):
        x, y = 24 + (i // 3) * 244, 72 + (i % 3) * 45
        percent = size / all_bytes * 100
        langs += [label(x, y, name, 16), label(x + 218, y, f"{percent:.1f}%", 15, "#a4bcae", anchor="end"),
                  f'<rect x="{x}" y="{y + 8}" width="218" height="4" rx="2" fill="#24372d"/>',
                  f'<rect x="{x}" y="{y + 8}" width="{218 * percent / 100:.2f}" height="4" rx="2" fill="{COLORS[i]}"/>']
    lang_svg = card("Top languages", "Top six languages by code bytes across public non-fork repositories.", 183, langs)

    first = days[0][0]
    sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    activity = heading("Contribution activity · 1 year")
    last_month = None
    last_panel = -1
    month_labels = []
    palette = ("#203229", "#24563d", "#298458", "#35ae73", "#60dfa1")
    for date, count in days:
        week = (date - sunday).days // 7
        row = (date.weekday() + 1) % 7
        panel, column = divmod(week, 27)
        x, y = 24 + column * 17, 76 + panel * 146 + row * 17
        if panel != last_panel:
            last_month = None
            last_panel = panel
        if date.month != last_month:
            marker = (panel, x, calendar.month_abbr[date.month])
            if month_labels and month_labels[-1][0] == panel and x - month_labels[-1][1] < 32:
                month_labels[-1] = marker
            else:
                month_labels.append(marker)
            last_month = date.month
        level = 0 if count == 0 else 1 if count < 3 else 2 if count < 6 else 3 if count < 10 else 4
        activity.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="2" fill="{palette[level]}">'
                        f'<title>{date.isoformat()}: {count} contributions</title></rect>')
    for panel, x, month in month_labels:
        activity.append(label(x, 66 + panel * 146, month, 12, "#a4bcae"))
    activity.append(label(24, 363, f"{total:,} contributions in the last year", 15, "#a4bcae"))
    activity_svg = card("Contribution activity", f"{total} contributions in the last year, weeks shown in two consecutive rows.", 383, activity)

    longest = run = 0
    previous = None
    for date, count in days:
        run = (run + 1 if previous == date - dt.timedelta(days=1) else 1) if count else 0
        longest = max(longest, run)
        previous = date
    counts = dict(days)
    cursor = today if counts.get(today, 0) else today - dt.timedelta(days=1)
    current = 0
    while counts.get(cursor, 0) > 0:
        current += 1
        cursor -= dt.timedelta(days=1)
    streak = heading("Contribution streak · 1 year")
    for x, value, caption in zip((24, 188, 352), (current, longest, sum(n > 0 for _, n in days)),
                                 ("Current days", "Longest days", "Active days")):
        streak += [label(x, 88, str(value), 32, "#45d597", 600), label(x, 113, caption, 15, "#a4bcae")]
    return {"stats.svg": stats_svg, "top-langs.svg": lang_svg, "activity.svg": activity_svg,
            "streak.svg": card("Contribution streak", "Current and longest daily streaks and active days in the last year.", 140, streak)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Render a saved JSON snapshot instead of calling GitHub.")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8-sig")) if args.input else fetch_data(os.environ.get("GH_TOKEN", ""))
    images = render(data)
    output = ROOT / "profile"
    output.mkdir(exist_ok=True)
    for name, svg in images.items():
        (output / name).write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
