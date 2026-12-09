#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""월별·시군구별 축제 / 마라톤 일정 페이지 (generate_pages.py 끝에서 호출, 매일 재생성).

URL: /월별/{YYYY-MM}.html · /월별/{YYYY-MM}/{지역}.html · /시군구/{지역}/{시군구}.html
     /마라톤일정/{YYYY-MM}.html · /마라톤일정/{지역}.html
기존 축제·마라톤 개별 페이지(/축제/, /마라톤/)로 연결한다.
"""
import re
import shutil
from collections import defaultdict
from datetime import date, datetime
from urllib.parse import quote

import generate_pages as g

DOCS = g.DOCS
DATA = g.DATA
BASE = "https://wooafest.wooahouse.com"
MIN_ITEMS = 3
MAX_CARDS = 120
FIRST_MONTH = "2025-01"
OUT_DIRS = ("월별", "시군구", "마라톤일정")
MARK_A = "<!-- cal-links:start -->"
MARK_B = "<!-- cal-links:end -->"
CITY_RX = re.compile(r"^[가-힣]+(?:시|군|구)$")


def d8(v):
    s = str(v or "").replace("-", "").replace("/", "").replace(".", "")
    return s[:8] if len(s) >= 8 and s[:8].isdigit() else ""


def months_between(s, e, cap=6):
    """YYYYMMDD 두 날짜가 걸치는 YYYY-MM 목록(최대 cap개)"""
    y, m = int(s[:4]), int(s[4:6])
    ey, em = int(e[:4]), int(e[4:6])
    out = []
    while (y, m) <= (ey, em) and len(out) < cap:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def festival_slug(name):
    return re.sub(r'[\\/:*?"<>|#%&]', "", name).strip().replace(" ", "_")


def city_of(address):
    toks = str(address or "").split()
    if len(toks) >= 2 and CITY_RX.match(toks[1]):
        return toks[1]
    return ""


def load_festivals():
    recs = g.load_json(DATA / "festival.json")
    if isinstance(recs, dict):
        recs = recs.get("records", [])
    out = []
    for r in recs:
        name = (r.get("축제명") or "").strip()
        s, e = d8(r.get("축제시작일자")), d8(r.get("축제종료일자"))
        if not name or not s:
            continue
        e = e or s
        if e < s:
            e = s
        slug = festival_slug(name)
        if not (DOCS / "축제" / f"{slug}.html").exists():
            continue
        addr = r.get("소재지도로명주소") or r.get("소재지지번주소") or ""
        region = g.get_region_from_address(addr)
        out.append({"name": name, "start": s, "end": e, "place": r.get("개최장소") or "", "addr": addr,
                    "region": region, "city": city_of(addr), "url": f"/축제/{slug}.html"})
    return out


def load_marathons():
    d = g.load_json(DATA / "marathon.json")
    recs = d.get("items", []) if isinstance(d, dict) else d
    out = []
    for r in recs:
        m = g.normalize_marathon_item(r)
        slug = r.get("slug") or r.get("id") or ""
        s = d8(m["startDate"])
        if not m["title"] or not slug or not s or not (DOCS / "마라톤" / f"{slug}.html").exists():
            continue
        out.append({"name": m["title"], "start": s, "end": d8(m["endDate"]) or s, "place": m["place"],
                    "addr": m["address"], "region": m["region"] if m["region"] in g.REGIONS else "", "city": "",
                    "url": f"/마라톤/{slug}.html", "fee": m["fee"]})
    return out


def fdate(s):
    return f"{s[:4]}.{s[4:6]}.{s[6:8]}"


def card(ev, today):
    st, en = ev["start"], ev["end"]
    when = fdate(st) + (f" ~ {fdate(en)}" if en != st else "")
    badge = g.dday_badge(en, st)
    return (f'<a href="{g.esc(ev["url"])}" class="event-card"><div class="event-card-title">{g.esc(ev["name"])}</div>'
            f'<div class="event-card-meta"><span>📅 {when}</span>'
            f'{"<span>📍 " + g.esc(ev["place"] or ev["addr"]) + "</span>" if (ev["place"] or ev["addr"]) else ""}</div>'
            f'<div class="event-card-badges">{badge}</div></a>')


def page(path, title, h1, lead, body, canonical, crumb_html, desc=None, emoji="🎪"):
    desc = (desc or re.sub(r"<[^>]+>", "", lead))[:155]
    html = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{g.esc(title)} | 우아축제</title>
<meta name="description" content="{g.esc(desc)}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{BASE}{canonical}">
<meta property="og:title" content="{g.esc(title)} | 우아축제">
<meta property="og:site_name" content="우아축제">
<meta property="og:description" content="{g.esc(desc)}">
<link rel="stylesheet" href="/css/style.css">
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#7C3AED">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-9ZGENFSXWC"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','G-9ZGENFSXWC');</script>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
</head>
<body>
{g.header_html()}
<div class="ad-top"><ins class="adsbygoogle" style="display:inline-block;width:728px;height:90px" data-ad-client="ca-pub-6464921081676309" data-ad-slot="7080296704"></ins></div>

<section class="page-hero">
  <h1>{emoji} {g.esc(h1)}</h1>
  <p>{g.esc(re.sub(r"<[^>]+>", "", lead))}</p>
</section>

<div class="section">
  <div class="breadcrumb"><a href="/">홈</a>{crumb_html}</div>
{body}
</div>

<div class="ad-middle"><ins class="adsbygoogle" style="display:inline-block;width:728px;height:90px" data-ad-client="ca-pub-6464921081676309" data-ad-slot="1419180025"></ins></div>

{g.COUPANG_HTML}
{g.footer_html()}
<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});(adsbygoogle=window.adsbygoogle||[]).push({{}});</script>
<script>window.PWA_CONFIG={{appName:"우아축제",themeColor:"#7C3AED",icon:"🎪",convertIds:[]}};</script>
<script src="/js/pwa-install.js"></script>
</body>
</html>'''
    p = DOCS / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")


def chips(pairs):
    return ('<div class="region-grid" style="margin:14px 0 22px;">' + "".join(
        f'<a href="{g.esc(u)}" class="region-link">{g.esc(t)}</a>' for t, u in pairs) + "</div>")


def ym_label(ym):
    return f"{ym[:4]}년 {int(ym[5:7])}월"


def region_counts(lst):
    c = defaultdict(int)
    for e in lst:
        if e["region"]:
            c[e["region"]] += 1
    return sorted(c.items(), key=lambda x: (-x[1], x[0]))


def grid(lst, today):
    shown = sorted(lst, key=lambda e: (e["start"], e["name"]))[:MAX_CARDS]
    s = '<div class="event-grid">' + "".join(card(e, today) for e in shown) + "</div>"
    if len(lst) > len(shown):
        s += f'<p style="font-size:.85rem;color:var(--text-secondary);margin-top:12px;">전체 {len(lst)}건 중 시작일이 빠른 {len(shown)}건을 보여줍니다. 지역별 페이지에서 나머지를 확인하세요.</p>'
    return s


def top_text(counts, n=3):
    return ", ".join(f"{r} {c}건" for r, c in counts[:n])


def run():
    for d in OUT_DIRS:
        p = DOCS / d
        if p.exists():
            shutil.rmtree(p)
    today = datetime.now().strftime("%Y%m%d")
    urls = []

    # ── 축제: 월별 ──
    fest = load_festivals()
    by_month = defaultdict(list)
    for e in fest:
        for ym in months_between(e["start"], e["end"]):
            if ym >= FIRST_MONTH:
                by_month[ym].append(e)
    months = sorted(m for m, l in by_month.items() if len(l) >= MIN_ITEMS)
    by_mr = defaultdict(list)
    for ym in months:
        for e in by_month[ym]:
            if e["region"]:
                by_mr[(ym, e["region"])].append(e)

    for ym in months:
        lst = by_month[ym]
        counts = region_counts(lst)
        label = ym_label(ym)
        i = months.index(ym)
        nav = [(ym_label(months[j]) + " 축제", f"/월별/{months[j]}.html") for j in (i - 1, i + 1) if 0 <= j < len(months)]
        rlinks = [(f"{r} {label} 축제 ({c})", f"/월별/{ym}/{r}.html") for r, c in counts if len(by_mr[(ym, r)]) >= MIN_ITEMS]
        lead = f"{label}에 열리는 전국 축제 {len(lst)}건의 일정입니다. 지역별로는 {top_text(counts)} 순으로 많습니다."
        body = (chips(nav + rlinks) if (nav or rlinks) else "") + grid(lst, today) + (
            f'<div style="background:var(--primary-light);border-radius:12px;padding:20px;margin:24px 0;font-size:.85rem;color:var(--text-secondary);line-height:1.9">'
            f'<strong style="color:var(--text-primary)">{label} 축제 안내</strong><br>{label}에 시작하거나 진행 중인 축제를 시작일 순으로 모았습니다. '
            f'행사 일정과 장소는 주최 측 사정으로 바뀔 수 있으니 방문 전에 공식 안내를 확인하세요.</div>')
        page(f"월별/{ym}.html", f"{label} 전국 축제 일정 {len(lst)}건", f"{label} 전국 축제", lead, body, f"/월별/{ym}.html",
             f'<span>›</span>월별<span>›</span>{label}')
        urls.append(f"/월별/{ym}.html")
        for r, c in counts:
            sub = by_mr[(ym, r)]
            if len(sub) < MIN_ITEMS:
                continue
            others = [(f"{r2} ({c2})", f"/월별/{ym}/{r2}.html") for r2, c2 in counts if r2 != r and len(by_mr[(ym, r2)]) >= MIN_ITEMS]
            cities = defaultdict(int)
            for e in sub:
                if e["city"]:
                    cities[e["city"]] += 1
            ctext = f" 시군구별로는 {top_text(sorted(cities.items(), key=lambda x: (-x[1], x[0])))} 순입니다." if cities else ""
            lead = f"{label} {r}에서 열리는 축제 {len(sub)}건의 일정입니다.{ctext}"
            body = grid(sub, today) + f'<h2 class="section-title" style="margin-top:28px">{label} 다른 지역 축제</h2>' + chips(
                others + [(f"{label} 전국 축제", f"/월별/{ym}.html")])
            page(f"월별/{ym}/{r}.html", f"{label} {r} 축제 일정 {len(sub)}건", f"{label} {r} 축제", lead, body, f"/월별/{ym}/{r}.html",
                 f'<span>›</span><a href="/월별/{ym}.html">{label}</a><span>›</span>{r}', emoji=g.REGION_EMOJI.get(r, "🎪"))
            urls.append(f"/월별/{ym}/{r}.html")

    # ── 축제: 시군구 (진행 중·예정 + 최근 1년) ──
    by_city = defaultdict(list)
    for e in fest:
        if e["region"] and e["city"] and e["end"] >= FIRST_MONTH.replace("-", "") + "01":
            by_city[(e["region"], e["city"])].append(e)
    for (r, c), lst in sorted(by_city.items()):
        if len(lst) < MIN_ITEMS:
            continue
        up = [e for e in lst if e["end"] >= today]
        mcount = defaultdict(int)
        for e in lst:
            mcount[int(e["start"][4:6])] += 1
        peak = sorted(mcount.items(), key=lambda x: (-x[1], x[0]))[:2]
        ptxt = f" 주로 {', '.join(str(m) + '월' for m, _ in peak)}에 열립니다." if peak else ""
        lead = f"{r} {c}에서 열린 축제·행사 {len(lst)}건 중 진행 중이거나 예정된 행사는 {len(up)}건입니다.{ptxt}"
        siblings = [(f"{c2} 축제 ({len(l2)})", f"/시군구/{r}/{c2}.html") for (r2, c2), l2 in sorted(by_city.items())
                    if r2 == r and c2 != c and len(l2) >= MIN_ITEMS][:24]
        body = grid(lst, today) + f'<h2 class="section-title" style="margin-top:28px">{r} 다른 시군구 축제</h2>' + chips(
            siblings + [(f"{r} 전체 축제·공연", f"/지역/{r}.html")])
        page(f"시군구/{r}/{c}.html", f"{c} 축제 일정 {len(lst)}건 ({r})", f"{c} 축제·행사 일정", lead, body, f"/시군구/{r}/{c}.html",
             f'<span>›</span><a href="/지역/{r}.html">{r}</a><span>›</span>{c}', emoji=g.REGION_EMOJI.get(r, "🎪"))
        urls.append(f"/시군구/{r}/{c}.html")

    # ── 마라톤 ──
    mar = load_marathons()
    mm = defaultdict(list)
    mr = defaultdict(list)
    for e in mar:
        mm[e["start"][:4] + "-" + e["start"][4:6]].append(e)
        if e["region"]:
            mr[e["region"]].append(e)
    mmonths = sorted(m for m, l in mm.items() if len(l) >= MIN_ITEMS)
    for ym in mmonths:
        lst = mm[ym]
        label = ym_label(ym)
        counts = region_counts(lst)
        lead = f"{label}에 열리는 전국 마라톤·러닝 대회 {len(lst)}건의 일정입니다. 지역별로는 {top_text(counts)} 순으로 많습니다."
        nav = [(ym_label(m) + " 마라톤", f"/마라톤일정/{m}.html") for m in mmonths if m != ym]
        body = chips(nav) + grid(lst, today)
        page(f"마라톤일정/{ym}.html", f"{label} 마라톤 대회 일정 {len(lst)}건", f"{label} 마라톤 대회", lead, body, f"/마라톤일정/{ym}.html",
             f'<span>›</span><a href="/분야/마라톤.html">마라톤</a><span>›</span>{label}', emoji="🏃")
        urls.append(f"/마라톤일정/{ym}.html")
    for r, lst in sorted(mr.items()):
        if len(lst) < MIN_ITEMS:
            continue
        mc = defaultdict(int)
        for e in lst:
            mc[int(e["start"][4:6])] += 1
        peak = sorted(mc.items(), key=lambda x: (-x[1], x[0]))[:2]
        lead = f"{r}에서 열리는 마라톤·러닝 대회 {len(lst)}건의 일정입니다. 대회가 가장 많은 달은 {', '.join(str(m) + '월' for m, _ in peak)}입니다."
        others = [(f"{r2} 마라톤 ({len(l2)})", f"/마라톤일정/{r2}.html") for r2, l2 in sorted(mr.items()) if r2 != r and len(l2) >= MIN_ITEMS]
        body = grid(lst, today) + '<h2 class="section-title" style="margin-top:28px">다른 지역 마라톤</h2>' + chips(others)
        page(f"마라톤일정/{r}.html", f"{r} 마라톤 대회 일정 {len(lst)}건", f"{r} 마라톤 대회", lead, body, f"/마라톤일정/{r}.html",
             f'<span>›</span><a href="/분야/마라톤.html">마라톤</a><span>›</span>{r}', emoji="🏃")
        urls.append(f"/마라톤일정/{r}.html")

    # ── 기존 페이지(홈·지역·분야)에 링크 구간 삽입 (매일 재생성되므로 매번 다시 넣는다) ──
    def block(title, pairs):
        if not pairs:
            return ""
        return (f"{MARK_A}<div class=\"section\" style=\"padding-top:8px\"><h2 class=\"section-title\">{g.esc(title)}</h2>"
                + chips(pairs) + f"</div>{MARK_B}\n")

    def patch(rel, html_block):
        p = DOCS / rel
        if not p.exists():
            return
        t = p.read_text(encoding="utf-8")
        t = re.sub(re.escape(MARK_A) + r".*?" + re.escape(MARK_B) + r"\n?", "", t, flags=re.S)
        if html_block:
            for anchor in ('<div class="ad-middle">', "{COUPANG}", "<footer"):
                if anchor in t:
                    t = t.replace(anchor, html_block + anchor, 1)
                    break
        p.write_text(t, encoding="utf-8")

    month_pairs = [(f"{ym_label(m)} 축제 ({len(by_month[m])})", f"/월별/{m}.html") for m in months if m >= today[:4] + "-01"]
    for r in g.REGIONS:
        pairs = [(f"{ym_label(m)} {r} 축제", f"/월별/{m}/{r}.html") for m in months if (m, r) in by_mr and len(by_mr[(m, r)]) >= MIN_ITEMS and m >= today[:4] + "-01"]
        pairs += [(f"{c} 축제", f"/시군구/{r}/{c}.html") for (r2, c), l in sorted(by_city.items()) if r2 == r and len(l) >= MIN_ITEMS]
        if r in mr and len(mr[r]) >= MIN_ITEMS:
            pairs.append((f"{r} 마라톤 일정", f"/마라톤일정/{r}.html"))
        patch(f"지역/{r}.html", block(f"{r} 월별·시군구별 축제", pairs))
    patch("분야/축제.html", block("월별 전국 축제 일정", month_pairs))
    patch("분야/마라톤.html", block("월별·지역별 마라톤 일정",
          [(f"{ym_label(m)} 마라톤", f"/마라톤일정/{m}.html") for m in mmonths] +
          [(f"{r} 마라톤", f"/마라톤일정/{r}.html") for r, l in sorted(mr.items()) if len(l) >= MIN_ITEMS]))
    patch("index.html", block("월별 전국 축제 일정", month_pairs[:12]))

    sp = DOCS / "sitemap.xml"
    if sp.exists():
        s = sp.read_text(encoding="utf-8")
        t = datetime.now().strftime("%Y-%m-%d")
        add = "\n".join(
            f"  <url><loc>{BASE}{quote(u, safe='/')}</loc><changefreq>weekly</changefreq><priority>0.6</priority><lastmod>{t}</lastmod></url>"
            for u in urls)
        s = s.replace("</urlset>", add + "\n</urlset>")
        sp.write_text(s, encoding="utf-8")
    print(f"  ✅ 월별·시군구·마라톤 일정 페이지 {len(urls)}개 (축제 {len(fest)}건, 마라톤 {len(mar)}건)")
    return urls
