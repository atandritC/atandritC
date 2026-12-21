"""Regenerates assets/activity.svg and assets/numbers.svg from public GitHub data.
Run by .github/workflows/update-stats.yml once a day. No token needed."""
import datetime as dt, json, os, re, urllib.request

USER = os.environ.get("GH_USER", "atandritC")
BG, CARD, INK, GOLD, EMBER, DIM, MUTED = "#0B0806", "#110B08", "#E8DCC4", "#C9A15A", "#C2561C", "#3A2418", "#8A7A66"
SERIF = "Georgia, 'Times New Roman', serif"
MONO = "'Courier New', Courier, monospace"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "readme-stats", "Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def contributions():
    html = get(f"https://github.com/users/{USER}/contributions")
    dates = dict(re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"', html))
    dates = {v: k for k, v in dates.items()}
    counts = {}
    for cid, text in re.findall(r'for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        if cid in dates:
            m = re.match(r"(\d+) contribution", text)
            counts[dates[cid]] = int(m.group(1)) if m else 0
    return sorted(counts.items())


def streaks(days):
    longest = cur = 0
    for _, n in days:
        cur = cur + 1 if n else 0
        longest = max(longest, cur)
    current = 0
    items = list(days)
    if items and items[-1][1] == 0:  # today not counted yet
        items = items[:-1]
    for _, n in reversed(items):
        if not n:
            break
        current += 1
    return current, longest


def profile():
    u = json.loads(get(f"https://api.github.com/users/{USER}"))
    stars, page = 0, 1
    while True:
        repos = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}"))
        stars += sum(r["stargazers_count"] for r in repos if not r.get("fork"))
        if len(repos) < 100:
            break
        page += 1
    return u["public_repos"], stars, u["followers"]


def activity_svg(days, total, stamp):
    W, H, L, R, T, B = 900, 260, 30, 30, 70, 46
    w, h = W - L - R, H - T - B
    peak = max([n for _, n in days] + [1])
    step = w / max(len(days) - 1, 1)
    pts = [(L + i * step, T + h - h * n / peak) for i, (_, n) in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{L},{T + h} {line} {L + w},{T + h}"
    months, seen = [], set()
    for i, (d, _) in enumerate(days):
        k = d[:7]
        if k not in seen and d[8:] <= "07":
            seen.add(k)
            months.append((L + i * step, dt.date.fromisoformat(d).strftime("%b").upper()))
    grid = "".join(f'<line x1="{L}" x2="{L + w}" y1="{T + h * f:.1f}" y2="{T + h * f:.1f}" stroke="{DIM}" stroke-opacity=".5" stroke-dasharray="2 4"/>' for f in (0, .5))
    mlabels = "".join(f'<text x="{x:.1f}" y="{H - 20}" font-family="{MONO}" font-size="10" letter-spacing="2" fill="{MUTED}">{m}</text>' for x, m in months)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{EMBER}" stop-opacity=".45"/><stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="{CARD}"/>
<text x="{L}" y="32" font-family="{MONO}" font-size="11" letter-spacing="4" fill="{EMBER}">CONTRIBUTION ACTIVITY</text>
<text x="{W - R}" y="32" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{GOLD}">{total:,} IN THE LAST YEAR</text>
<text x="{W - R}" y="50" text-anchor="end" font-family="{MONO}" font-size="9" letter-spacing="2" fill="{MUTED}">UPDATED {stamp}</text>
{grid}
<polygon points="{area}" fill="url(#a)"/>
<polyline points="{line}" fill="none" stroke="{EMBER}" stroke-width="1.4" stroke-linejoin="round"/>
<line x1="{L}" x2="{L + w}" y1="{T + h}" y2="{T + h}" stroke="{DIM}"/>
{mlabels}
<rect y="{H - 3}" width="{W}" height="3" fill="{EMBER}"/>
</svg>'''


def numbers_svg(stats, stamp):
    W, H = 900, 170
    cw = (W - 40) / len(stats)
    cells = []
    for i, (label, val) in enumerate(stats):
        cx = 20 + cw * i + cw / 2
        cells.append(f'<text x="{cx:.1f}" y="52" text-anchor="middle" font-family="{MONO}" font-size="10" letter-spacing="3" fill="{EMBER}">{label}</text>'
                     f'<text x="{cx:.1f}" y="108" text-anchor="middle" font-family="{SERIF}" font-size="40" fill="{INK}">{val:,}</text>')
        if i:
            x = 20 + cw * i
            cells.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="36" y2="124" stroke="{DIM}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<rect width="{W}" height="{H}" fill="{CARD}"/>
{"".join(cells)}
<text x="30" y="152" font-family="{MONO}" font-size="9" letter-spacing="2" fill="{MUTED}">UPDATED {stamp}</text>
<rect y="{H - 3}" width="{W}" height="3" fill="{EMBER}"/>
</svg>'''


if __name__ == "__main__":
    days = contributions()
    total = sum(n for _, n in days)
    current, longest = streaks(days)
    repos, stars, followers = profile()
    stamp = dt.date.today().strftime("%d %b %Y").upper()
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "activity.svg"), "w").write(activity_svg(days, total, stamp))
    stats = [("CONTRIBUTIONS", total), ("DAY STREAK", current), ("BEST STREAK", longest),
             ("REPOSITORIES", repos), ("STARS", stars), ("FOLLOWERS", followers)]
    open(os.path.join(OUT, "numbers.svg"), "w").write(numbers_svg(stats, stamp))
    print(stats)
