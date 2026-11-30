"""Git 개발 활동 보고서 생성기.

사용법 (Git 저장소 루트에서):
    python audit.py                 # 현재 브랜치 기준
    python audit.py --branch main   # 특정 브랜치 기준
    python audit.py --no-open       # 브라우저 자동 열기 끔

결과: 저장소 루트에 git-audit-report.html 생성 후 브라우저로 연다.
외부 패키지 없이 Python 표준 라이브러리 + git 만 사용한다.
"""

import argparse
import html
import os
import subprocess
import sys
import webbrowser
from datetime import date, datetime, timedelta, timezone

REPORT_NAME = "git-audit-report.html"
ANOMALY_GAP = timedelta(hours=24)


# ---------------------------------------------------------------- git

def run_git(args, cwd):
    """git 명령을 실행해 stdout(문자열)을 돌려준다. 실패하면 None."""
    try:
        out = subprocess.run(
            ["git", "-c", "core.quotepath=false",
             "-c", "i18n.logOutputEncoding=UTF-8", *args],
            cwd=cwd, capture_output=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.decode("utf-8", errors="replace")


def find_repo_root():
    """스크립트 위치 → 현재 폴더 순으로 Git 저장소 루트를 찾는다."""
    here = os.path.dirname(os.path.abspath(__file__))
    for start in (here, os.getcwd()):
        top = run_git(["rev-parse", "--show-toplevel"], start)
        if top:
            return os.path.normpath(top.strip())
    return None


def current_branch(repo):
    name = (run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo) or "").strip()
    return name or "HEAD"


def read_commits(repo, branch):
    """[(hash, author, author_dt, committer_dt, subject), ...] 오래된 순."""
    sep = "\x1f"
    fmt = sep.join(["%H", "%an", "%aI", "%cI", "%s"])
    raw = run_git(["log", branch, f"--format={fmt}", "--reverse"], repo)
    if raw is None:
        return None
    commits = []
    for line in raw.splitlines():
        parts = line.split(sep)
        if len(parts) < 5:
            continue
        h, author, a_iso, c_iso, subject = parts[:5]
        commits.append((h, author, datetime.fromisoformat(a_iso),
                        datetime.fromisoformat(c_iso), subject))
    return commits


# ---------------------------------------------------------------- 통계

def build_stats(commits, today):
    # 일자는 작성(author) 시각의 그 지역 날짜 기준
    per_day = {}
    for _, _, a_dt, _, _ in commits:
        d = a_dt.date()
        per_day[d] = per_day.get(d, 0) + 1

    first = min(per_day)
    last_day = max(today, max(per_day))
    span = (last_day - first).days + 1
    days = [first + timedelta(days=i) for i in range(span)]
    series = [(d, per_day.get(d, 0)) for d in days]

    total = len(commits)
    active = sum(1 for _, n in series if n)
    busiest_day, busiest_n = max(series, key=lambda x: (x[1], -x[0].toordinal()))

    now = datetime.now(timezone.utc)
    anomalies = []
    for h, author, a_dt, c_dt, subject in commits:
        reasons = []
        if a_dt > now:
            reasons.append("미래 작성 시각")
        if c_dt > now:
            reasons.append("미래 반영 시각")
        gap = abs(c_dt - a_dt)
        if gap >= ANOMALY_GAP:
            reasons.append(f"작성·반영 차이 {gap.days}일 {gap.seconds // 3600}시간")
        if reasons:
            anomalies.append((h[:8], author, a_dt, c_dt, subject, ", ".join(reasons)))

    authors = {}
    for _, author, _, _, _ in commits:
        authors[author] = authors.get(author, 0) + 1

    return {
        "first": first, "today": today, "span": span, "total": total,
        "series": series, "active": active,
        "busiest": (busiest_day, busiest_n),
        "avg_day": total / span, "avg_active": total / active if active else 0,
        "anomalies": anomalies,
        "authors": sorted(authors.items(), key=lambda x: -x[1]),
    }


# ---------------------------------------------------------------- 렌더링

def fmt_num(x):
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return s


def kdate(d):
    return f"{d.year}. {d.month}. {d.day}."


def chart_svg(series):
    W, H = 720, 400
    L, R, T, B = 40, 12, 14, 34
    pw, ph = W - L - R, H - T - B
    peak = max(n for _, n in series) or 1
    n = len(series)
    slot = pw / n
    bw = max(1.5, min(14.0, slot * 0.62))

    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="일별 커밋 막대 그래프">',
           '<defs><linearGradient id="bar" x1="0" y1="0" x2="0" y2="1">'
           '<stop offset="0" stop-color="#2f5fd8"/><stop offset="1" stop-color="#1fa8c4"/>'
           '</linearGradient></defs>']

    # y 눈금 0, 1/4, 2/4, 3/4, max
    ticks = sorted({round(peak * k / 4) for k in range(5)})
    for t in ticks:
        y = T + ph - ph * t / peak
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
        out.append(f'<text x="{L - 8}" y="{y + 4:.1f}" class="ytick">{t}</text>')

    for i, (d, c) in enumerate(series):
        if not c:
            continue
        h = ph * c / peak
        x = L + slot * i + (slot - bw) / 2
        y = T + ph - h
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" '
                   f'rx="1" fill="url(#bar)"><title>{d.isoformat()} · {c}회</title></rect>')

    # x 라벨: 처음 / 가운데 / 끝
    for i, anchor in ((0, "start"), (n // 2, "middle"), (n - 1, "end")):
        x = L + slot * i + slot / 2
        if anchor == "start":
            x = L
        elif anchor == "end":
            x = W - R
        out.append(f'<text x="{x:.1f}" y="{H - 10}" class="xtick" '
                   f'text-anchor="{anchor}">{series[i][0].strftime("%m-%d")}</text>')
    out.append("</svg>")
    return "\n".join(out)


CSS = """
:root{--ink:#121826;--sub:#5b6474;--line:#e6ebf3;--card:#fff;--accent:#2f5fd8;--ok:#14935a;--warn:#d0302f}
*{box-sizing:border-box}
body{margin:0;font-family:Pretendard,"Apple SD Gothic Neo","Malgun Gothic","Segoe UI",system-ui,sans-serif;
 color:var(--ink);background:linear-gradient(160deg,#eef3fc 0%,#f6f8fc 45%,#eef6fb 100%);min-height:100vh}
.wrap{max-width:1120px;margin:0 auto;padding:40px 28px 56px}
.eyebrow{font-size:13px;font-weight:800;letter-spacing:.14em;color:var(--accent)}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px}
h1{font-size:44px;margin:6px 0 4px;letter-spacing:-.02em}
.meta{color:var(--sub);font-size:14px}
button{border:0;background:#e3ebfb;color:#1f47b0;font-weight:700;font-size:14px;padding:10px 16px;border-radius:10px;cursor:pointer}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:26px 0 18px}
.card{background:var(--card);border-radius:18px;box-shadow:0 1px 2px rgba(20,40,90,.05),0 8px 24px rgba(20,40,90,.06);padding:20px 22px}
.kpi .lbl{font-size:13px;color:var(--sub)}
.kpi .val{font-size:30px;font-weight:800;margin-top:10px;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.kpi .val small{font-size:15px;font-weight:600;margin-left:2px}
.main{display:grid;grid-template-columns:1fr 320px;gap:16px}
.ct{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}
.ct h2,.side h2{font-size:18px;margin:0}
.ct span{font-size:12px;color:var(--sub)}
svg{width:100%;height:auto;display:block}
.grid{stroke:var(--line);stroke-width:1}
.ytick,.xtick{font-size:11px;fill:#7a8394}
.ytick{text-anchor:end}
.side{display:flex;flex-direction:column;gap:10px}
.side h2{margin-bottom:6px}
.stat{border:1px solid var(--line);border-radius:12px;padding:12px 14px;background:#fbfcfe}
.stat .lbl{font-size:12px;color:var(--sub)}
.stat .val{font-size:20px;font-weight:800;margin-top:4px;font-variant-numeric:tabular-nums}
.stat .note{font-size:12px;color:var(--sub);margin-top:4px;line-height:1.5}
.ok{color:var(--ok)}.warn{color:var(--warn)}
.extra{margin-top:16px}
.extra h2{font-size:18px;margin:0 0 10px}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line)}
th{color:var(--sub);font-weight:600}
td.num{text-align:right;font-variant-numeric:tabular-nums}
code{font-family:Consolas,monospace;font-size:12px}
footer{margin-top:22px;font-size:12px;color:var(--sub)}
@media (max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.main{grid-template-columns:1fr}}
@media print{body{background:#fff}button{display:none}.card{box-shadow:none;border:1px solid var(--line)}
 .wrap{padding:0}.main{grid-template-columns:1fr 280px}}
"""


def repo_name(repo):
    url = (run_git(["remote", "get-url", "origin"], repo) or "").strip().rstrip("/")
    if url:
        return url.rsplit("/", 1)[-1].rsplit(":", 1)[-1].removesuffix(".git")
    return os.path.basename(repo)


def render_report(repo, branch, s):
    name = html.escape(repo_name(repo))
    bday, bn = s["busiest"]
    an = s["anomalies"]
    an_cls = "warn" if an else "ok"

    authors_rows = "".join(
        f"<tr><td>{html.escape(a)}</td><td class='num'>{c}회</td>"
        f"<td class='num'>{c / s['total'] * 100:.1f}%</td></tr>"
        for a, c in s["authors"])

    anomaly_block = ""
    if an:
        rows = "".join(
            f"<tr><td><code>{h}</code></td><td>{html.escape(a_dt.strftime('%Y-%m-%d %H:%M'))}</td>"
            f"<td>{html.escape(c_dt.strftime('%Y-%m-%d %H:%M'))}</td>"
            f"<td>{html.escape(subj[:60])}</td><td>{html.escape(why)}</td></tr>"
            for h, _, a_dt, c_dt, subj, why in an)
        anomaly_block = (
            "<section class='card extra'><h2>시각 이상 신호 상세</h2><table>"
            "<tr><th>커밋</th><th>작성 시각</th><th>반영 시각</th><th>메시지</th><th>사유</th></tr>"
            f"{rows}</table></section>")

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Git 개발 활동 보고서 · {name}</title>
<style>{CSS}</style></head>
<body><div class="wrap">
<div class="eyebrow">GIT REPOSITORY AUDIT</div>
<div class="head">
  <div><h1>Git 개발 활동 보고서</h1>
  <div class="meta">{name} · {html.escape(branch)} 브랜치</div></div>
  <button onclick="window.print()">PDF / 인쇄</button>
</div>

<div class="kpis">
  <div class="card kpi"><div class="lbl">첫 커밋</div><div class="val">{kdate(s['first'])}</div></div>
  <div class="card kpi"><div class="lbl">보고서 기준일</div><div class="val">{kdate(s['today'])}</div></div>
  <div class="card kpi"><div class="lbl">관찰 기간</div><div class="val">{s['span']}<small>일</small></div></div>
  <div class="card kpi"><div class="lbl">전체 커밋</div><div class="val">{s['total']}<small>회</small></div></div>
</div>

<div class="main">
  <section class="card">
    <div class="ct"><h2>일별 커밋 추이</h2><span>0회 날짜 포함</span></div>
    {chart_svg(s['series'])}
  </section>
  <aside class="card side">
    <h2>활동 요약</h2>
    <div class="stat"><div class="lbl">가장 활발한 날</div>
      <div class="val">{bday.isoformat()} · {bn}회</div></div>
    <div class="stat"><div class="lbl">활동일</div>
      <div class="val">{s['active']}일 ({s['active'] / s['span'] * 100:.1f}%)</div>
      <div class="note">전체 관찰 기간 대비</div></div>
    <div class="stat"><div class="lbl">하루 / 활동일 평균</div>
      <div class="val">{fmt_num(s['avg_day'])} / {fmt_num(s['avg_active'])}회</div></div>
    <div class="stat"><div class="lbl">시각 이상 신호</div>
      <div class="val {an_cls}">{len(an)}건</div>
      <div class="note">미래 작성 또는 작성·반영 시각 24시간 이상 차이.
      이상 신호가 곧 조작을 의미하지는 않습니다.</div></div>
  </aside>
</div>

<section class="card extra"><h2>작성자별 커밋</h2><table>
<tr><th>작성자</th><th class="num" style="text-align:right">커밋</th><th style="text-align:right">비율</th></tr>
{authors_rows}</table></section>
{anomaly_block}

<footer>생성 시각 {generated} · 일자는 커밋 작성 시각 기준 · audit.py</footer>
</div></body></html>
"""


def render_help(reason):
    cwd = html.escape(os.getcwd())
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<title>Git 저장소를 찾지 못했습니다</title><style>{CSS}</style></head>
<body><div class="wrap"><div class="eyebrow">GIT REPOSITORY AUDIT</div>
<h1>Git 저장소를 찾지 못했습니다</h1>
<section class="card extra">
<p>{html.escape(reason)}</p>
<p>현재 실행 폴더: <code>{cwd}</code></p>
<ol>
<li>Git이 설치되어 있는지 확인: PowerShell에서 <code>git --version</code></li>
<li><code>audit.py</code>를 프로젝트 저장소 <b>루트</b>(<code>.git</code> 폴더가 있는 곳)에 복사</li>
<li>그 폴더에서 PowerShell을 열고 <code>python audit.py</code> 실행</li>
<li>커밋이 하나도 없다면 먼저 커밋을 만든 뒤 다시 실행</li>
</ol></section></div></body></html>
"""


# ---------------------------------------------------------------- main

def write_and_open(path, content, open_browser):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"보고서 생성: {path}")
    if open_browser:
        webbrowser.open("file:///" + os.path.abspath(path).replace("\\", "/"))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Git 개발 활동 보고서 생성")
    ap.add_argument("--branch", help="기준 브랜치 (기본: 현재 브랜치)")
    ap.add_argument("--no-open", action="store_true", help="브라우저를 열지 않음")
    args = ap.parse_args()
    open_browser = not args.no_open

    repo = find_repo_root()
    if repo is None:
        path = os.path.join(os.getcwd(), REPORT_NAME)
        write_and_open(path, render_help("이 폴더와 상위 폴더에서 Git 저장소를 찾지 못했습니다."),
                       open_browser)
        return 1

    branch = args.branch or current_branch(repo)
    commits = read_commits(repo, branch)
    if not commits:
        path = os.path.join(repo, REPORT_NAME)
        write_and_open(path, render_help(f"'{branch}' 브랜치에서 커밋을 읽지 못했습니다."),
                       open_browser)
        return 1

    stats = build_stats(commits, date.today())
    path = os.path.join(repo, REPORT_NAME)
    write_and_open(path, render_report(repo, branch, stats), open_browser)

    print(f"첫 커밋 {stats['first']} · 관찰 {stats['span']}일 · 전체 {stats['total']}회 · "
          f"활동일 {stats['active']}일 · 이상 신호 {len(stats['anomalies'])}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
