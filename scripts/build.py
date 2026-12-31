#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""몇 헤르츠 — 정적 사이트 빌드.

data/snapshot.json · data/answers.json · data/discovery.json (scripts/fetch.py가 저장)을 읽어
dist/ 에 정적 HTML(검사 홈·질문 4·브랜드 40·카테고리·Hz 결과 8·방법·개인정보·휴대전화·404),
페이지별 og 이미지, sitemap.xml, robots.txt 를 만든다.

- API 키는 쓰지 않는다 (빌드 입력은 저장된 JSON 뿐).
- 모든 숫자는 data/*.json 에서 읽는다. 문구에 손으로 적은 숫자는 없다.
"""
import html
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(ROOT)

SITE_URL = "https://myeot-hz.deed.page"
SITE_NAME = "몇 헤르츠"
TAGLINE = "AI가 1위로 뽑은 보청기, 부모님은 몇 Hz부터 안 들리는가"
KST = timezone(timedelta(hours=9))

snap = json.load(open("data/snapshot.json", encoding="utf-8"))
answers_doc = json.load(open("data/answers.json", encoding="utf-8"))
disc = json.load(open("data/discovery.json", encoding="utf-8"))

WEEK = snap["week_start"]              # 2026-12-27
PREV_WEEK = snap.get("previous_week")  # 2026-12-20
METHOD = snap.get("methodology_version") or ""
RANKINGS = snap["rankings"]
QUESTIONS = snap["questions"]
HISTORY = snap["history"]
MATRIX = snap["matrix"]
HISTORY_WEEKS = HISTORY["weeks"]
NEXT_WEEK = (datetime.strptime(WEEK, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d")

CAT_URL = "https://www.genrank.com/ko-kr/c/products-health-hearing"


def _vh(path):
    import hashlib
    try:
        return hashlib.md5(open(path, "rb").read()).hexdigest()[:8]
    except Exception:
        return "1"


CSS_V = _vh("static/style.css")
JS_V = _vh("static/app.js")


def q_url(slug):
    return "https://www.genrank.com/ko-kr/q/" + quote(slug)


def e_url(slug):
    return "https://www.genrank.com/ko-kr/e/" + quote(slug)


def esc(s):
    return html.escape(str(s), quote=True)


def comma(n):
    try:
        return f"{int(n):,}"
    except Exception:
        return str(n)


def esc_attr(s):
    return html.escape(str(s), quote=True)


def md_lite(text):
    """AI 답변 원문(마크다운 비슷한 글)을 읽을 수 있는 HTML 로 가볍게 정리한다.
    굵게(**), 제목(#), 목록(-), 표(|), 링크([글](주소))만 다룬다. 원문의 뜻은 바꾸지 않는다."""
    t = text.replace("\r\n", "\n").replace("\r", "\n")
    # 마크다운 링크 [글](주소) → 글  (인용 주소는 아래 인용 목록에 따로 보여 준다)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"\1", t)
    lines = t.split("\n")
    out = []
    in_ul = False
    in_p = []

    def flush_p():
        if in_p:
            para = "\n".join(in_p).strip()
            if para:
                para = esc(para)
                para = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", para)
                para = re.sub(r"`([^`]+)`", r"\1", para)
                out.append("<p>" + para + "</p>")
            in_p.clear()

    def close_ul():
        nonlocal in_ul
        if in_ul:
            out.append("</ul>")
            in_ul = False

    for raw in lines:
        line = raw.rstrip()
        s = line.strip()
        if not s:
            flush_p(); close_ul(); continue
        # 가로줄·표 구분선
        if re.match(r"^-{3,}$", s) or re.match(r"^\*{3,}$", s) or re.match(r"^_{3,}$", s):
            continue
        if re.match(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?$", s):
            continue
        if s.startswith("|") and s.endswith("|") and s.count("|") >= 2:
            flush_p(); close_ul()
            cells = [c.strip() for c in s.strip("|").split("|")]
            cells = [c for c in cells if c != ""]
            if cells:
                txt = " · ".join(esc(c) for c in cells)
                txt = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", txt)
                out.append("<p>" + txt + "</p>")
            continue
        if re.match(r"^#{1,6}\s+", s):
            flush_p(); close_ul()
            out.append("<h4>" + esc(re.sub(r"^#{1,6}\s+", "", s).replace("**", "")) + "</h4>")
            continue
        m = re.match(r"^[-*•]\s+(.*)$", s)
        if m:
            flush_p()
            if not in_ul:
                out.append("<ul>"); in_ul = True
            item = esc(m.group(1))
            item = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", item)
            out.append("<li>" + item + "</li>")
            continue
        close_ul()
        in_p.append(s)
    flush_p(); close_ul()
    return "\n".join(out)


# ---------- 브랜드 슬러그(주소용, ASCII) ----------
BRAND_SLUGS = {
    "벨톤": "beltone", "인텐트": "intent",
    "포낙-오데오-l30-r": "phonak-audeo-l30-r", "시그니아-실크-c-g-ix": "signia-silk-charge-go-ix",
    "포낙-인피니오-스피어-계열": "phonak-infinio-sphere", "오티콘-f300": "oticon-f300",
    "포낙-루미티-l30": "phonak-lumity-l30", "리사운드": "resound",
    "국민건강보험공단": "nhis", "피스넷-히어링": "pisenet-hearing",
    "스타키-제네시스-ai-16": "starkey-genesis-ai-16", "오티콘-베릿-verit": "oticon-verit",
    "오티콘-f400-oticon": "oticon-f400", "own-si-iic": "oticon-own-si-iic",
    "starkey-genesis-ai": "starkey-genesis-ai", "오티콘-질-zeal": "oticon-zeal",
    "버나폰": "bernafon", "올커뮤니케이션-스마트힐-cic": "allcommunication-smartheal-cic",
    "starkey-genesis-ai-20": "starkey-genesis-ai-20", "오티콘-own-시리즈": "oticon-own",
    "phonak-lyric": "phonak-lyric", "시그니아-퓨어-c-g-3ax": "signia-pure-charge-go-3ax",
    "파라다이스-p30": "phonak-paradise-p30", "시그니아-퓨어-2ax": "signia-pure-2ax",
    "jabra-enhance-자브라-엔핸스": "jabra-enhance", "올리브에어-베이직": "oliveair-basic",
    "mdhearing-neo-xs-pro": "mdhearing-neo-xs-pro", "파라다이스-p50": "phonak-paradise-p50",
    "스타키-evolv-ai-1200": "starkey-evolv-ai-1200", "elehear-beyond-hearing-aid": "elehear-beyond",
    "포낙-오데오-루미티": "phonak-audeo-lumity", "포낙-virto-infinio": "phonak-virto-infinio",
    "유니트론": "unitron", "렉스톤": "rexton",
}


def brand_slug(r):
    s = r["slug"]
    if re.fullmatch(r"[a-z0-9-]+", s):
        return s
    return BRAND_SLUGS.get(s, "brand-%d" % r["rank"])


BRAND_BY_SLUG = {brand_slug(r): r for r in RANKINGS}

# ---------- 발견 숫자 ----------
D = disc
N_IMG = 0


# ---------- OG 이미지 ----------
F_SERIF_B = "static/fonts/GowunBatang-Bold.ttf"
F_SERIF_R = "static/fonts/GowunBatang-Regular.ttf"
F_SANS_XB = "static/fonts/Pretendard-ExtraBold.otf"
F_SANS_B = "static/fonts/Pretendard-Bold.otf"
F_SANS_SB = "static/fonts/Pretendard-SemiBold.otf"
F_SANS_R = "static/fonts/Pretendard-Regular.otf"


def fnt(path, size):
    return ImageFont.truetype(path, size)


def wrap_text(draw, text, font, max_w):
    """한글이 섞인 글을 max_w 픽셀 안에서 줄바꿈(어절 단위, 너무 길면 글자 단위)."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textlength(trial, font=font) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                if draw.textlength(w, font=font) > max_w:
                    chunk = ""
                    for ch in w:
                        if draw.textlength(chunk + ch, font=font) > max_w:
                            lines.append(chunk); chunk = ch
                        else:
                            chunk += ch
                    cur = chunk
                else:
                    cur = w
        if cur:
            lines.append(cur)
    return lines


PAPER = (243, 239, 230)
INK = (22, 25, 28)
SOFT = (71, 77, 84)
FAINT = (120, 125, 131)
LINE = (214, 207, 189)
RED = (192, 56, 44)
BLUE = (30, 78, 121)


def make_og(filename, kicker, title, sub=None, hz=None, big=None):
    """1200×630 공유 그림. 종이색 + 먹색 + 붉은 한계선 하나, 아래에 주파수 눈금."""
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # 격자 눈금(옅은 가로줄)
    for y in range(90, H, 44):
        d.line([(0, y), (W, y)], fill=(233, 228, 216), width=1)
    # 왼쪽 붉은 띠
    d.rectangle([0, 0, 12, H], fill=RED)
    # 위: 브랜드 · 출처
    d.text((64, 40), "몇 헤르츠", font=fnt(F_SERIF_B, 40), fill=INK)
    d.text((236, 56), "GenRank.com 보청기 편", font=fnt(F_SANS_SB, 22), fill=FAINT)
    right = "출처: GenRank.com · %s 주" % WEEK
    f = fnt(F_SANS_SB, 22)
    d.text((W - 64 - d.textlength(right, font=f), 56), right, font=f, fill=FAINT)
    d.line([(64, 104), (W - 64, 104)], fill=INK, width=2)

    y = 140
    if kicker:
        fk = fnt(F_SANS_B, 26)
        d.rectangle([64, y + 4, 76, y + 30], fill=RED)
        d.text((92, y), kicker, font=fk, fill=RED)
        y += 48
    if big:
        fb = fnt(F_SANS_XB, 172)
        d.text((60, y - 16), big, font=fb, fill=INK)
        y += 190
        ft = fnt(F_SERIF_B, 46)
        for ln in wrap_text(d, title, ft, W - 140)[:2]:
            d.text((64, y), ln, font=ft, fill=INK); y += 58
    else:
        ft = fnt(F_SERIF_B, 58)
        lines = wrap_text(d, title, ft, W - 150)
        maxlines = 3 if sub else 4
        if len(lines) > maxlines:
            ft = fnt(F_SERIF_B, 48)
            lines = wrap_text(d, title, ft, W - 150)[:maxlines + 1]
        for ln in lines[:maxlines + (0 if sub else 1)]:
            d.text((64, y), ln, font=ft, fill=INK)
            y += int(ft.size * 1.3)
    if sub:
        fs = fnt(F_SANS_R, 30)
        y += 6
        for ln in wrap_text(d, sub, fs, W - 150)[:2]:
            d.text((64, y), ln, font=fs, fill=SOFT); y += 40

    # 아래 주파수 축
    axis_y = 548
    d.line([(64, axis_y), (W - 64, axis_y)], fill=INK, width=2)
    faxis = fnt(F_SANS_SB, 20)
    ticks = [1000, 2000, 4000, 8000, 12000, 16000, 20000]
    import math
    for tk in ticks:
        x = 64 + (W - 128) * (math.log(tk / 1000) / math.log(20))
        d.line([(x, axis_y - 7), (x, axis_y + 7)], fill=INK, width=2)
        lab = "%dk" % (tk // 1000) if tk >= 1000 else str(tk)
        lw = d.textlength(lab, font=faxis)
        d.text((x - lw / 2, axis_y + 12), lab, font=faxis, fill=FAINT)
    if hz:
        x = 64 + (W - 128) * (math.log(hz / 1000) / math.log(20))
        d.line([(x, axis_y - 70), (x, axis_y)], fill=RED, width=5)
        d.ellipse([x - 10, axis_y - 12, x + 10, axis_y + 8], fill=RED)
        lab = ("%s Hz" % comma(hz))
        fl = fnt(F_SANS_B, 22)
        lw = d.textlength(lab, font=fl)
        d.text((min(max(x - lw / 2, 64), W - 64 - lw), axis_y - 100), lab, font=fl, fill=RED)
    d.text((64, H - 42), "myeot-hz.deed.page", font=fnt(F_SANS_R, 20), fill=FAINT)
    foot_r = "진단이 아닙니다 · 폰으로 재는 참고값"
    fr = fnt(F_SANS_R, 20)
    d.text((W - 64 - d.textlength(foot_r, font=fr), H - 42), foot_r, font=fr, fill=FAINT)
    os.makedirs("dist/og", exist_ok=True)
    img.save("dist/og/" + filename, optimize=True)
    return "og/" + filename


# ---------- 공통 HTML ----------
ROBOTS_NOINDEX = '<meta name="robots" content="noindex">'

def head(*, title, desc, path, og, root, jsonld=None, noindex=False):
    can = SITE_URL + path
    og_url = SITE_URL + "/" + og if og else SITE_URL + "/og/home.png"
    ld = ""
    if jsonld:
        ld = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc_attr(desc)}">
<link rel="canonical" href="{esc_attr(can)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc_attr(SITE_NAME)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc_attr(title)}">
<meta property="og:description" content="{esc_attr(desc)}">
<meta property="og:url" content="{esc_attr(can)}">
<meta property="og:image" content="{esc_attr(og_url)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc_attr(title)}">
<meta name="twitter:description" content="{esc_attr(desc)}">
<meta name="twitter:image" content="{esc_attr(og_url)}">
<meta name="theme-color" content="#F3EFE6">
{ROBOTS_NOINDEX if noindex else ""}
<link rel="icon" href="{root}static/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}static/style.css?v={CSS_V}">
<script src="{root}static/app.js?v={JS_V}" defer></script>
{ld}</head>
<body>
<header class="top"><div class="top-in">
  <a class="brand" href="{root}index.html"><span class="brand-word">몇 헤르츠</span><span class="brand-sub">GENRANK.COM 보청기 편</span></a>
  <nav class="top-nav" aria-label="차례">
    <a href="{root}index.html#test">검사</a>
    <a href="{root}index.html#answers">AI 답 24편</a>
    <a href="{root}category/index.html">보청기 순위</a>
    <a href="{root}about/index.html">방법·출처</a>
  </nav>
</div></header>
"""


FOOTER = """<footer class="foot"><div class="wrap">
  <div class="foot-row">
    <span class="src">출처: GenRank.com</span>
    <span><a href="{root}about/index.html">방법·출처</a> · <a href="{root}privacy/index.html">개인정보</a> · <a href="{root}category/index.html">보청기 순위 {week}</a></span>
  </div>
  <p>순위와 AI 답변 숫자는 GenRank.com이 {week} 주(방법론 {method}·한국 지수)에 측정한 ‘보청기’ 질문 4개의 응답에서 나옵니다. GenRank.com 이용약관 3조에 따라 출처를 밝혀 씁니다. 이 사이트는 GenRank.com의 승인을 받은 것이 아니며, 순위는 제품의 품질·판매량이 아니라 AI 답변에 이름이 나온 정도를 GenRank.com이 계산한 값입니다.</p>
  <p>고음 한계 검사는 진단이 아닙니다. 폰 모양·브라우저·이어폰에 따라 결과가 달라질 수 있습니다. 소리가 비정상적으로 들리거나 대화가 불편하면 이비인후과에서 청력검사를 받으세요.</p>
</div></footer>
</body>
</html>
"""


def page(*, path, title, desc, og, root, body, jsonld=None, noindex=False, body_class=""):
    """path: URL path starting with '/' e.g. '/q/x/' ; root relative prefix e.g. '../../'."""
    doc = head(title=title, desc=desc, path=path, og=og, root=root, jsonld=jsonld, noindex=noindex)
    doc += body
    doc += FOOTER.replace("{root}", root).replace("{week}", WEEK).replace("{method}", esc(METHOD))
    cls = (' class="%s"' % body_class) if body_class else ""
    doc = doc.replace("<body>", "<body" + cls + ">", 1)
    out = "dist" + path + "index.html"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    return out


def write_file(path, txt):
    out = "dist" + path
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(txt)


# ---------- 답변 집계 도우미 ----------
MODEL_ORDER = [m["name"] for m in snap.get("models", [])] or []


def answers_for(q_slug):
    return [a for a in answers_doc["answers"] if a["question_slug"] == q_slug]


def model_mention(q_slug, name):
    pats = {
        "Phonak": r"포낙|Phonak", "Oticon": r"오티콘|Oticon", "Signia": r"시그니아|Signia",
        "Starkey": r"스타키|Starkey", "Widex": r"와이덱스|Widex", "벨톤": r"벨톤|Beltone",
        "국민건강보험공단": r"국민건강보험공단|건강보험공단",
    }.get(name, re.escape(name.split("(")[0].strip()[:6]))
    qs = [a for a in answers_for(q_slug) if re.search(pats, a["response_text"], re.I)]
    return len(qs)


def named_in_answers(name):
    return sum(1 for a in answers_doc["answers"] if re.search(re.escape(name.split("(")[0].strip()[:5]), a["response_text"], re.I))


# ---------- 1. 홈 ----------
FREQS = [4000, 8000, 10000, 12000, 14000, 16000, 18000, 20000]
BRACKETS = {
    4000: ("4,000 Hz — 말소리 고음의 경계", "4,000 Hz 언저리"),
    8000: ("70대 이상 참고 구간", "70대 이상"),
    10000: ("60대 참고 구간", "60대"),
    12000: ("50대 참고 구간", "50대"),
    14000: ("40대 참고 구간", "40대"),
    16000: ("30대 참고 구간", "30대"),
    18000: ("20대 참고 구간", "20대"),
    20000: ("20대 이하 참고 구간", "20대 이하"),
}
AGE_TABLE = [
    ("20대 이하", "18.5 kHz", 20000),
    ("20~29세", "18 kHz", 18000),
    ("30~39세", "16.5 kHz", 16000),
    ("40~49세", "14.5 kHz", 14000),
    ("50~59세", "12.5 kHz", 12000),
    ("60~69세", "9.5 kHz", 10000),
    ("70~79세", "9 kHz 미만", 8000),
]

foaf = D["hearing_test_answers"]
hz_ans = D["hz_answers"]
db_ans = D["db_answers"]
subs = D["subsidy_answers"]
amt = D["amount_117_131_answers"]
price = D["price_manwon_answers"]
n_ok = D["answers_ok"]
n_q = D["questions"]

# AI별 청력검사 편수
pm = D["per_model"]
pm_sorted = sorted(pm.items(), key=lambda kv: (-kv[1]["hearing_test"], kv[0]))
pm_line = " · ".join("%s %d/%d" % (esc(k), v["hearing_test"], v["answers"]) for k, v in pm_sorted)
pq = D["per_question"]
pq_line = " · ".join("%s %d/%d" % (esc(q["text"]), pq[q["slug"]]["hearing_test"], pq[q["slug"]]["answers"]) for q in QUESTIONS)

# 순위 뽑기
top6 = RANKINGS[:6]
top10 = RANKINGS[:10]
hist_points = {}
for p in HISTORY["points"]:
    hist_points.setdefault(p["entity_id"], {})[p["week_start"]] = p.get("rank")
hist_name = {e["id"]: e["name"] for e in HISTORY["entities"]}
nhis = next((r for r in RANKINGS if r["name"] == "국민건강보험공단"), None)
nhis_series = hist_points.get(nhis["id"], {}) if nhis else {}

rank_delta = lambda r: ("" if r.get("previous_rank") is None else
                        ("<span class='up'>▲%d</span>" % (r["previous_rank"] - r["rank"]) if r["previous_rank"] > r["rank"] else
                         ("<span class='down'>▼%d</span>" % (r["rank"] - r["previous_rank"]) if r["previous_rank"] < r["rank"] else
                          "<span class='flat'>—</span>")))


def rank_rows(rows, root, show_delta=True):
    out = []
    for r in rows:
        bs = brand_slug(r)
        d = ""
        if show_delta and r.get("previous_rank") is not None:
            if r["previous_rank"] > r["rank"]:
                d = " · 지난주 %d위 · <span class='up'>▲%d</span>" % (r["previous_rank"], r["previous_rank"] - r["rank"])
            elif r["previous_rank"] < r["rank"]:
                d = " · 지난주 %d위 · <span class='down'>▼%d</span>" % (r["previous_rank"], r["rank"] - r["previous_rank"])
            else:
                d = " · 지난주와 같은 자리"
        out.append(
            f'<li class="rank-row"><span class="r-rank">{r["rank"]}</span>'
            f'<a class="r-name" href="{root}brand/{bs}/index.html">{esc(r["name"])}</a>'
            f'<span class="r-score">점수 {r["score"]:.1f}</span>'
            f'<span class="r-sub">{esc("GenRank.com 보청기 순위 · " + WEEK + " 주")}{d}</span></li>')
    return "\n".join(out)


q_chips = "".join(
    f'<li><a href="q/{q["slug"]}/index.html">{esc(q["text"])}</a></li>' for q in QUESTIONS)

home_body = f"""<main class="site">
<div class="wrap">
<section class="hero">
  <p class="kicker">부모님 댁 TV 볼륨이 커진 날 밤 · 60초</p>
  <h1>AI가 1위로 뽑은 보청기,<br>부모님은 몇 Hz부터 안 들리는가</h1>
  <p class="lead">이어폰을 끼고 버튼을 누르면 폰이 4,000 Hz부터 20,000 Hz까지 고음을 하나씩 올려 보냅니다. 마지막으로 들린 곳이 부모님(또는 내) 귀의 고음 한계입니다. 그 아래에는 AI 6곳이 ‘보청기’를 추천한 답 {n_ok}편에서 센 숫자를 붙였습니다.</p>
  <p class="micro">병원 청력검사가 아닙니다 · 아무것도 서버로 보내지 않습니다 · 결과는 이 브라우저에만 저장됩니다</p>
</section>

<section class="panel" id="test" aria-label="고음 한계 검사">
  <div id="saved-banner" class="status-box" hidden></div>
  <div id="from-banner" class="test-alert" hidden></div>

  <div id="t-idle">
    <h2>고음 한계 재기</h2>
    <ol class="steps">
      <li>이어폰이나 헤드폰을 끼웁니다. 블루투스 이어폰은 16 kHz 위를 잘라 보내는 경우가 있어 <b>유선 이어폰</b>이 가장 정확합니다.</li>
      <li>폰의 미디어 볼륨을 <b>50%</b>에 둡니다. 검사 중에는 볼륨을 바꾸지 마세요.</li>
      <li>조용한 곳에서 <b>[검사 시작]</b>을 누르고, 소리가 들리는 동안 <b>[들려요]</b>를 누릅니다. 처음 안 들리면 한 번 더 들려드립니다.</li>
    </ol>
    <button class="btn big" id="btn-start" type="button">검사 시작 — 4,000 Hz부터</button>
    <p class="test-note">고음 8개 · 1분 · 소리는 한 번에 1.5초, 귀에 아프면 [그만하기]를 누르세요. 이 검사는 귀 질환을 진단하지 않습니다.</p>
    <div id="t-alert" class="test-alert" hidden role="alert"></div>
  </div>

  <div id="t-run" class="test-stage" hidden>
    <p class="test-progress" id="test-progress">8개 중 1번째 고음</p>
    <div class="hz-now" id="hz-now">4,000<small>Hz</small></div>
    <span class="tone-flag" id="tone-flag" hidden>삐— 재생 중</span>
    <canvas id="wave" width="640" height="96" aria-hidden="true"></canvas>
    <p class="test-q" id="test-q">삐 소리가 들렸나요?</p>
    <div class="ans-row">
      <button class="btn" id="btn-heard" type="button">들려요</button>
      <button class="btn" id="btn-missed" type="button">안 들려요</button>
    </div>
    <div class="btn-row"><button class="btn ghost small-btn" id="btn-stop" type="button">그만하기</button></div>
    <p class="test-note">귀에 무리가 가지 않게 소리는 짧게 한 번만 냅니다. 잘 안 들려도 볼륨을 올리지 말고 ‘안 들려요’를 누르세요.</p>
  </div>

  <div id="t-result" hidden>
    <p class="result-kicker">고음 한계</p>
    <div class="result-hz" id="res-hz">12,000<small>Hz</small></div>
    <p class="result-bracket" id="res-bracket"></p>
    <p class="result-note" id="res-note"></p>
    <div id="res-compare" class="status-box" hidden></div>
    <table class="freq-table" aria-label="주파수별 들림">
      <thead><tr><th>고음</th><th style="text-align:right">결과</th></tr></thead>
      <tbody id="res-table"></tbody>
    </table>
    <div class="btn-row">
      <button class="btn" id="btn-share" type="button">부모님께 보내기</button>
      <button class="btn ghost" id="btn-copy-result" type="button">결과 문장 복사</button>
    </div>
    <div class="btn-row">
      <button class="btn ghost" id="btn-print" type="button">상담 카드 인쇄</button>
      <button class="btn ghost" id="btn-ics" type="button">3개월 뒤 다시 (.ics)</button>
      <a class="btn ghost" id="btn-hz-page" href="hz/12000/index.html" hidden>이 결과 주소</a>
    </div>
    <div class="btn-row"><button class="btn ghost small-btn" id="btn-again" type="button">다시 재기</button></div>
    <p class="test-note" id="share-msg" hidden></p>
  </div>
</section>

<section id="answers">
  <h2>AI 6곳은 ‘청력검사’를 {D["hearing_test_times"]}번 말했고, 몇 Hz인지는 한 번도 말하지 않았습니다</h2>
  <p>GenRank.com이 <b>{WEEK} 주</b>에 측정한 ‘보청기’ 질문 {n_q}개에 대한 AI 6곳의 답 {n_ok}편 전부에서 센 값입니다. (방법론 {esc(METHOD)} · 한국 지수)</p>
  <div class="defs">
    <div class="def"><div class="def-n is-blue">{foaf}<small>편 / {n_ok}편</small></div>
      <p class="def-t"><b>‘청력검사’(또는 ‘청각검사’)라고 말한 답.</b> 모두 {D["hearing_test_times"]}번 나옵니다.
      <span class="sub">AI별: {pm_line}</span>
      <span class="sub">질문별: {pq_line}</span></p></div>
    <div class="def"><div class="def-n is-red">{hz_ans}<small>편</small></div>
      <p class="def-t"><b>Hz·kHz 숫자를 말한 답.</b> 주파수 숫자를 적은 답은 한 편도 없습니다. dB 숫자를 말한 답은 {db_ans}편(‘경도 26~40 dB’).</p></div>
    <div class="def"><div class="def-n">{subs}<small>편</small></div>
      <p class="def-t"><b>보조금·지원금·급여를 말한 답.</b> 그중 {amt}편은 ‘117만 9천 원’~‘131만 원’을 숫자로 적습니다.
      <span class="sub">이번 주 GenRank.com 보청기 순위에 국민건강보험공단이 {esc(str(nhis["rank"]))}위(지난주 {esc(str(nhis["previous_rank"]))}위)로 올라 있습니다.</span></p></div>
    <div class="def"><div class="def-n">{price}<small>편</small></div>
      <p class="def-t"><b>가격을 ‘만 원’으로 적은 답.</b> 포낙 루미티 L30 약 99만 원, 오티콘 F300 약 99만 원, 스타키 제네시스 AI 16 약 98만 원(한쪽, 판매처에 따라 다름).</p></div>
  </div>
  <p class="micro">이 숫자들이 궁금하다면 질문을 눌러 답 전문을 보세요. 각 답 옆에 GenRank.com 원문 질문 링크와 측정 주가 있습니다.</p>
  <ul class="chips" id="answers-list">{q_chips}</ul>
  <p class="test-alert" id="answers-empty" hidden>이번 주에는 저장된 AI 답이 비어 있습니다. 질문 목록과 순위는 지난주({PREV_WEEK}) 스냅샷을 보고 있습니다.</p>
  <div class="status-box" id="data-status" role="status" aria-live="polite">
    <div class="st-line"><span class="status-dot" aria-hidden="true"></span><span id="data-status-text">불러오는 중… 저장된 스냅샷을 다시 읽고 있습니다.</span></div>
    <div class="st-line" style="margin-top:8px"><button class="btn ghost small-btn" id="btn-reload-data" type="button">저장된 스냅샷 다시 읽기</button>
    <span class="micro">느림·실패·빈 결과를 이 줄에 알립니다. 주소에 <code>?state=error</code>·<code>?state=slow</code>·<code>?state=empty</code>를 붙여 그 화면을 볼 수 있습니다.</span></div>
  </div>
</section>

<section id="ranking">
  <h2>AI 6곳이 1위로 부르는 보청기</h2>
  <p>GenRank.com 보청기 순위 · <b>{WEEK} 주</b> · {D["brands_total"]}개 가운데 40위까지를 저장했습니다. 1~4위(포낙·오티콘·시그니아·스타키)는 10주(2026-10-25~{WEEK}) 동안 자리가 한 번도 바뀌지 않았습니다. 점수는 제품 품질이 아니라 AI 답변에 이름이 나온 정도로 GenRank.com이 계산한 값입니다.</p>
  <ol class="rank-list">{rank_rows(top6, "")}</ol>
  <p class="micro"><a href="category/index.html">40위 전체와 ‘어느 AI가 이름을 불렀나’ 보기 →</a> · <a href="{CAT_URL}" rel="noopener">GenRank.com 보청기 순위 원문</a></p>
</section>

<section id="next">
  <h2>검사 뒤에 할 세 가지</h2>
  <h3>1. 부모님께 링크를 보냅니다</h3>
  <p>검사 결과의 [부모님께 보내기]를 누르면 <code>{SITE_URL}/?from=12000</code> 처럼 보낸 사람의 한계가 붙은 주소가 복사됩니다. 받은 분이 자기 폰에서 같은 검사를 하면, 두 사람의 한계가 나란히 서서 보입니다.</p>
  <h3>2. 상담 카드 인쇄</h3>
  <p>고음 한계와 주파수별 들림, AI 답 {n_ok}편이 말한 보조금 숫자({amt}편이 ‘117만 9천~131만 원’), 상담 때 물어볼 세 가지(시험 착용 기간 · 충전식 여부 · 보조금 대상)를 한 장으로 인쇄합니다. 보청기 센터나 이비인후과에 들고 가세요.</p>
  <h3>3. 3개월 뒤 다시</h3>
  <p>[3개월 뒤 다시 (.ics)]를 누르면 90일 뒤 저녁 8시에 울리는 달력 파일을 받습니다. 같은 폰·같은 이어폰으로 다시 재면 그사이 달라졌는지 보입니다.</p>
</section>

<section class="evidence" id="demo">
  <h2>시연 영상 (88초)</h2>
  <p class="micro">홈에서 검사를 하고, 결과·부모님께 보내기·발견 숫자·순위·질문 페이지·390px 화면까지 실제 화면으로 담았습니다. 소리는 검사 장면의 4,000·8,000 Hz 두 고음뿐입니다.</p>
  <video controls preload="metadata" playsinline poster="og/home.png" width="1280" height="720" style="width:100%;height:auto;display:block;border:1px solid var(--line);background:#000">
    <source src="demo.mp4" type="video/mp4">
    <a href="demo.mp4">demo.mp4 내려받기</a>
  </video>
  <p class="micro"><a href="demo.mp4">demo.mp4 직접 열기</a> · 1280×720 · H.264 · {round(os.path.getsize("static/demo.mp4")/1048576, 1) if os.path.exists("static/demo.mp4") else 0} MB</p>
</section>

<section class="evidence" id="mobile">
  <h2>휴대전화 화면 (390 × 844)</h2>
  <p class="sec-note micro">같은 페이지를 390px 폭으로 띄운 실제 화면입니다. 두 장 모두 <a href="mobile/index.html">/mobile/</a>에서 390px iframe으로 열립니다.</p>
  <figure><img src="static/mobile-390.png" alt="몇 헤르츠 홈과 결과 화면의 390px 휴대전화 화면" width="800" height="846" loading="lazy"><figcaption>왼쪽: 홈(검사 패널과 발견 숫자) · 오른쪽: /hz/12000/ 결과 페이지. 실제 크롬 390×844 캡처.</figcaption></figure>
</section>
</div>
</main>

<section id="counsel" aria-hidden="true">
  <h2>보청기 상담 카드 — 몇 헤르츠</h2>
  <p style="font-size:13px;color:#444">이 카드는 폰으로 잰 고음 한계를 상담 때 보여 주기 위한 참고 자료입니다. 병원 청력검사 결과가 아닙니다.</p>
  <div class="c-line"><span style="font-size:13px;color:#444">고음 한계</span><div class="c-hz" id="c-hz">—</div><div id="c-age" style="font-weight:700">—</div><div id="c-date" style="font-size:13px;color:#444">—</div></div>
  <div class="c-line"><strong>주파수별</strong><ul id="c-freqs" style="font-size:14px;columns:2;margin-top:6px"></ul></div>
  <div class="c-line"><strong>AI 6곳의 ‘보청기’ 답 {n_ok}편에서 (GenRank.com · {WEEK} 주)</strong>
    <ul style="font-size:14px">
      <li>{foaf}편이 ‘청력검사’를 말했습니다. Hz·kHz 숫자를 말한 답은 {hz_ans}편.</li>
      <li>{subs}편이 보조금·지원금을 말했고, {amt}편이 ‘117만 9천 원’~‘131만 원’을 적었습니다.</li>
      <li>GenRank.com 보청기 순위 1~6위: {' · '.join(esc(r['name']) for r in top6)}</li>
    </ul></div>
  <div class="c-line"><strong>상담 때 물어볼 것</strong>
    <ol style="font-size:14px"><li>시험 착용 기간과 반납 조건이 있나요?</li><li>충전식인가요, 배터리 교체식인가요?</li><li>보조금(국민건강보험공단) 대상인가요?</li></ol></div>
  <p style="font-size:12px;color:#555">출처: GenRank.com · 몇 헤르츠 {SITE_URL}/</p>
</section>
"""

home_og = make_og("home.png", "고음 한계 검사 · 60초 · 폰이 청력검사기가 됩니다",
                  "AI가 1위로 뽑은 보청기, 부모님은 몇 Hz부터 안 들리는가",
                  sub="4,000→20,000 Hz 이어폰 검사 · AI 6곳의 보청기 답 24편 중 청력검사 14편·Hz 0편 · 출처: GenRank.com", hz=12000)
home_jsonld = {
    "@context": "https://schema.org", "@type": "WebApplication",
    "name": SITE_NAME + " — " + TAGLINE, "url": SITE_URL + "/",
    "applicationCategory": "HealthApplication", "operatingSystem": "Web",
    "inLanguage": "ko",
    "description": "폰으로 고음 한계를 재고, GenRank.com이 측정한 AI 6곳의 보청기 추천과 견주는 정적 웹앱.",
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
    "isAccessibleForFree": True,
}
page(path="/", title="몇 헤르츠 — " + TAGLINE, desc=f"폰으로 60초 만에 고음 한계를 재고, AI 6곳이 '보청기'를 추천한 답 {n_ok}편에서 찾은 사실(청력검사 {foaf}편, Hz {hz_ans}편)과 GenRank.com 보청기 순위를 봅니다.",
     og="og/home.png", root="", body=home_body, jsonld=home_jsonld, body_class="home")

# ---------- 상담 카드 인쇄용 CSS 보강 ----------
# (style.css 의 @media print 규칙과 함께 동작)

# ---------- 2. 질문 페이지 ----------
for q in QUESTIONS:
    slug = q["slug"]
    q_answers = answers_for(slug)
    qok = [a for a in q_answers if a["status"] == "ok"]
    qd = pq.get(slug, {"hearing_test": 0, "answers": len(qok)})
    blocks = []
    for a in q_answers:
        flag = ' <span class="m-flag">청력검사 언급</span>' if re.search(r"청력\s*검사|청각\s*검사", a["response_text"]) else ""
        cites = a.get("citations") or []
        cite_html = ""
        if cites:
            lis = []
            for c in cites[:14]:
                u = c.get("url") or ""
                title = c.get("title") or c.get("domain") or u
                dom = c.get("domain") or ""
                if u.startswith("http"):
                    lis.append(f'<li>{esc(dom)} — <a href="{esc_attr(u)}" rel="nofollow noopener" target="_blank">{esc(title[:120])}</a></li>')
                else:
                    lis.append(f'<li>{esc(title[:140])}</li>')
            cite_html = '<ul class="cite"><li><b>이 답이 인용한 곳</b> (' + str(len(cites)) + '곳 중 ' + str(min(len(cites), 14)) + ')</li>' + "".join(lis) + "</ul>"
        noted = ""
        if a["status"] != "ok":
            noted = '<p class="micro">상태: ' + esc(a["status"]) + ' — 이 AI는 이번 주에 답을 내지 않았습니다.</p>'
        blocks.append(f"""<article class="answer" id="m-{esc(a['model_id'].replace('/', '-'))}">
  <div class="answer-h"><h3>{esc(a["model_name"])}</h3><span class="m-meta">측정 {esc((a.get("measured_at") or WEEK)[:10])} · {esc(a["status"])}</span>{flag}</div>
  {noted}
  <div class="answer-body">{md_lite(a["response_text"]) if a["response_text"] else "<p>답이 비어 있습니다.</p>"}</div>
  {cite_html}
</article>""")
    other_q = [x for x in QUESTIONS if x["slug"] != slug]
    other_html = " · ".join(f'<a href="../{x["slug"]}/index.html">{esc(x["text"])}</a>' for x in other_q)
    q_body = f"""<main class="site"><div class="wrap narrow">
<p class="kicker">GenRank.com 질문 · {WEEK} 주 측정 · AI 6곳</p>
<h1>{esc(q["text"])}</h1>
<p class="lead">이 질문에 AI 6곳이 <b>{len(qok)}편</b>의 답을 냈습니다. 그중 <b>{qd["hearing_test"]}편</b>이 ‘청력검사’(또는 ‘청각검사’)를 말했고, <b>{sum(1 for a in qok if re.search(r"Hz|헤르츠|kHz", a["response_text"]))}편</b>이 Hz·kHz 숫자를 말했습니다. 아래는 답 전문입니다.</p>
<p class="micro">측정 주 {WEEK} (이전 측정 {PREV_WEEK}) · 방법론 {esc(METHOD)} · <a href="{q_url(slug)}" rel="noopener">GenRank.com에서 이 질문 원문 보기 →</a> · <a href="../../category/index.html">보청기 순위 40위</a></p>
<div class="btn-row"><a class="btn ghost small-btn" href="../../index.html#test">내 고음 한계 재기</a><a class="btn ghost small-btn" href="../../index.html#answers">발견 숫자로 돌아가기</a></div>
{''.join(blocks)}
<p class="micro" style="margin-top:22px">다른 질문: {other_html}</p>
</div></main>"""
    og = make_og("q-%s.png" % slug, "GenRank.com 질문 · %s 주" % WEEK, q["text"],
                 sub=f"AI 6곳의 답 {len(qok)}편 · 청력검사 {qd['hearing_test']}편 · Hz {sum(1 for a in qok if re.search(r'Hz|헤르츠|kHz', a['response_text']))}편")
    page(path=f"/q/{slug}/", title=f"{q['text']} — AI 6곳의 답 {len(qok)}편 | 몇 헤르츠",
         desc=f"GenRank.com {WEEK} 주 측정. '{q['text']}'에 대한 AI 6곳(ChatGPT·Claude·Gemini·구글 AI 개요·네이버 AI)의 답 {len(qok)}편 전문과 인용, 청력검사 {qd['hearing_test']}편·Hz 숫자 0편.",
         og=og, root="../../", body=q_body,
         jsonld={"@context": "https://schema.org", "@type": "QAPage", "mainEntity": {"@type": "Question", "name": q["text"], "answerCount": len(qok), "text": q["text"]}})

# ---------- 3. 브랜드 페이지 ----------
for r in RANKINGS:
    bs = brand_slug(r)
    n_named = named_in_answers(r["name"])
    hist = hist_points.get(r["id"], {})
    hist_line_parts = []
    for w in HISTORY_WEEKS:
        if w in hist:
            hist_line_parts.append(f"{w[5:].replace('-', '.')} {hist[w]}위")
    hist_line = " → ".join(hist_line_parts) if hist_line_parts else "10주 기록에 이 이름이 들어 있는 주가 없습니다."
    q_rows = []
    for q in QUESTIONS:
        c = model_mention(q["slug"], r["name"])
        q_rows.append(f'<li><a href="../../q/{q["slug"]}/index.html">{esc(q["text"])}</a> — 답 6편 중 <b>{c}편</b>이 이름을 부름</li>')
    b_body = f"""<main class="site"><div class="wrap narrow">
<p class="kicker">GenRank.com 보청기 순위 · {WEEK} 주</p>
<h1>{esc(r["name"])}</h1>
<p class="result-bracket">보청기 {esc(str(D["brands_total"]))}개 가운데 <b>{r["rank"]}위</b> · 점수 {r["score"]:.2f}{(" · 지난주 " + str(r["previous_rank"]) + "위") if r.get("previous_rank") else ""}</p>
<p class="lead">GenRank.com은 AI 6곳에게 같은 질문을 하고 답변에 나온 브랜드를 세어 순위를 냅니다. 이 순위는 제품의 품질이나 판매량 순위가 아닙니다. AI 답 {n_ok}편 가운데 이 이름은 <b>{n_named}편</b>에 나왔습니다(원문 글자 기준).</p>
<p class="micro">측정 주 {WEEK} · 방법론 {esc(METHOD)} · <a href="{e_url(r["slug"])}" rel="noopener">GenRank.com에서 ‘{esc(r["name"])}’ 보기 →</a> · <a href="../../category/index.html">보청기 순위 전체</a> · <a href="{CAT_URL}" rel="noopener">GenRank.com 카테고리</a></p>
<h3>어느 질문의 답에서 불렸나</h3>
<ul>{''.join(q_rows)}</ul>
<h3>최근 10주 순위</h3>
<p class="micro">{WEEK} 주까지 열 주: {esc(hist_line)}</p>
<div class="btn-row"><a class="btn ghost small-btn" href="../../index.html#test">내 고음 한계 재기</a><a class="btn ghost small-btn" href="../../index.html#answers">AI 답 {n_ok}편 숫자 보기</a></div>
</div></main>"""
    og = make_og("brand-%s.png" % bs, "GenRank.com 보청기 순위 · %s 주" % WEEK, r["name"],
                 sub="%d위 · %s개 중 · 점수 %.1f · 지난주 %s" % (r["rank"], D["brands_total"], r["score"], r.get("previous_rank") or "-"))
    page(path=f"/brand/{bs}/", title=f"{r['name']} — GenRank.com 보청기 {r['rank']}위 ({WEEK} 주) | 몇 헤르츠",
         desc=f"GenRank.com {WEEK} 주 보청기 순위 {r['rank']}위 {r['name']} (점수 {r['score']:.1f}). AI 6곳의 답 {n_ok}편 중 {n_named}편에 이름이 나왔고, 질문별 멘션과 10주 순위, GenRank.com 원문 링크.",
         og=og, root="../../", body=b_body,
         jsonld={"@context": "https://schema.org", "@type": "WebPage", "name": r["name"], "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"}})

# ---------- 4. 카테고리 페이지 ----------
surf = MATRIX["surfaces"]
mrows = MATRIX["rows"][:10]
m_head = "<tr><th>순위·이름</th>" + "".join(f"<th>{esc(s['name'])} <span class='flat'>({s['weight']}%)</span></th>" for s in surf) + "<th>합</th></tr>"
m_body = ""
for row in mrows:
    cells = {c["model_id"]: c for c in row["cells"]}
    tds = "".join(f"<td class='num'>{cells.get(s['model_id'], {}).get('mentions', 0)}</td>" for s in surf)
    m_body += f"<tr><td><b>{row['rank']}</b> {esc(row['name'])}</td>{tds}<td class='num'><b>{row['total']['mentions']}</b>/{row['total']['trials']}</td></tr>"

cat_body = f"""<main class="site"><div class="wrap wide">
<p class="kicker">GenRank.com 보청기 카테고리 · {WEEK} 주 · 방법론 {esc(METHOD)}</p>
<h1>보청기 — AI 6곳이 이름을 부른 {esc(str(D["brands_total"]))}개</h1>
<p class="lead">GenRank.com이 {WEEK} 주에 측정한 ‘보청기’(products-health-hearing) 순위입니다. 질문 4개에 대한 AI 6곳의 답 {n_ok}편에서 이름이 나온 정도로 매깁니다. 40위까지 저장했고, 각 이름에서 GenRank.com 원문으로 갑니다.</p>
<p class="micro">측정 주 {WEEK} · 이전 측정 {PREV_WEEK} · 방법론 {esc(METHOD)} · <a href="{CAT_URL}" rel="noopener">GenRank.com 보청기 카테고리 원문 →</a></p>
<h2>순위 1~40위</h2>
<ol class="rank-list">{rank_rows(RANKINGS, "../")}</ol>

<h2>어느 AI가 이름을 불렀나 (최근 4주, 96번 답 중)</h2>
<p class="micro">GenRank.com /categories/products-health-hearing/matrix 응답. 칸은 그 AI가 그 이름을 부른 답의 수입니다. 가중치(%)는 GenRank.com의 점수 반영 비중입니다.</p>
<div class="table-wrap"><table class="data">{m_head}{m_body}</table></div>

<h2>질문 4개</h2>
<ul>{''.join(f'<li><a href="../q/{q["slug"]}/index.html">{esc(q["text"])}</a> <span class="micro">— {esc(q["slug"])} · {q.get("weeks_measured")}주 측정</span></li>' for q in QUESTIONS)}</ul>

<h2>10주 동안</h2>
<p>1~4위(포낙·오티콘·시그니아·스타키)는 2026-10-25 주부터 {WEEK} 주까지 열 주 동안 한 번도 자리가 바뀌지 않았습니다. 국민건강보험공단은 24위에서 {esc(str(nhis["rank"]))}위로 올랐습니다 — AI 답변은 보조금 기관을 브랜드처럼 부릅니다.</p>
</div></main>"""
cat_og = make_og("category.png", "GenRank.com 보청기 순위 · %s 주" % WEEK, "AI 6곳이 이름을 부른 보청기 193개",
                 sub="1포낙 · 2오티콘 · 3시그니아 · 4스타키 · 5와이덱스 · 6벨톤 — 10주 동안 1~4위 그대로", hz=12000)
page(path="/category/", title=f"보청기 순위 40위 — GenRank.com {WEEK} 주 | 몇 헤르츠",
     desc=f"GenRank.com {WEEK} 주 보청기 순위 1~40위(193개 중). AI 6곳의 언급 수·어느 AI가 불렀는지·질문 4개와 10주 변화. 출처: GenRank.com.",
     og=cat_og, root="../", body=cat_body)

# ---------- 5. Hz 결과 페이지 ----------
for hz in FREQS:
    lab, short = BRACKETS[hz]
    me_row = None
    for age, med, mark in AGE_TABLE:
        if mark == hz:
            me_row = age
    rows = ""
    for age, med, mark in AGE_TABLE:
        cls = ' class="me"' if age == me_row else ""
        rows += f'<tr{cls}><td>{age}</td><td>{med}</td></tr>'
    hz_body = f"""<main class="site"><div class="wrap narrow">
<p class="kicker">고음 한계 결과 · 몇 헤르츠</p>
<h1>{comma(hz)} Hz까지 들리는 귀</h1>
<p class="result-bracket">참고 구간: <b>{esc(lab)}</b></p>
<p class="lead">대화의 고음(4,000 Hz)은 들리고, {comma(hz)} Hz에서 멈춘 귀입니다. 이 페이지는 폰 검사에서 나온 한계를 가리키는 공유 주소입니다. 내 귀도 60초면 잴 수 있습니다.</p>
<div class="btn-row"><a class="btn" href="../../index.html#test">내 고음 한계 재기</a><a class="btn ghost" href="../../index.html">몇 헤르츠 홈으로</a></div>
<h2>나이대별 중앙값과 견주기</h2>
<p class="micro">성인 645명 연구(Rodríguez Valiente, 2015; 60 dB 음량 기준)의 중앙값. 사람마다, 기기마다 다르며 진단이 아닙니다.</p>
<table class="data age-table"><thead><tr><th>나이대</th><th style="text-align:right">들리는 가장 높은 고음(중앙값)</th></tr></thead><tbody>{rows}</tbody></table>
<p class="micro">이 검사는 폰 미디어 볼륨 50%에서 4,000 Hz부터 20,000 Hz까지 8개 고음을 들려주고, 처음 안 들린 지점 바로 아래를 한계로 적습니다. 볼륨이 크면 1~2 kHz 더 높게 나오고, 블루투스 이어폰은 16 kHz 위를 자르기도 합니다.</p>
<h2>이 한계를 들고 무엇을 하나</h2>
<p>AI 6곳에 ‘보청기’를 물은 답 {n_ok}편 중 {foaf}편이 ‘청력검사’를 말했지만, Hz 숫자를 말한 답은 {hz_ans}편이었습니다. 한계를 적어 두고 보청기 상담이나 이비인후과 청력검사 때 이야기하세요. <a href="../../index.html#answers">24편에서 센 숫자 보기 →</a></p>
</div></main>"""
    hz_og = make_og("hz-%d.png" % hz, "고음 한계 · GenRank.com 보청기 편 · %s 주" % WEEK, "%s Hz까지 들리는 귀" % comma(hz), sub="참고 구간: %s" % lab, hz=hz)
    page(path=f"/hz/{hz}/", title=f"고음 한계 {comma(hz)} Hz — {short} 참고 구간 | 몇 헤르츠",
         desc=f"{comma(hz)} Hz까지 들리는 귀. 나이대별 중앙값과 견주고, AI 6곳의 보청기 답 {n_ok}편(청력검사 {foaf}편·Hz {hz_ans}편)을 봅니다. 출처: GenRank.com.",
         og=hz_og, root="../../", body=hz_body,
         jsonld={"@context": "https://schema.org", "@type": "WebPage", "name": f"고음 한계 {comma(hz)} Hz", "description": f"{comma(hz)} Hz — {lab}"})

# ---------- 6. 방법·출처 ----------
age_rows = "".join(f"<tr><td>{a}</td><td>{m}</td></tr>" for a, m, _ in AGE_TABLE)
about_body = f"""<main class="site"><div class="wrap narrow">
<p class="kicker">방법·출처·한계</p>
<h1>어떻게 재고, 무엇을 읽었나</h1>
<h2>1. 고음 한계 검사</h2>
<p>이어폰을 끼고 폰의 미디어 볼륨을 50%에 둔 뒤, <b>4,000 · 8,000 · 10,000 · 12,000 · 14,000 · 16,000 · 18,000 · 20,000 Hz</b> 여덟 개의 사인파를 하나씩 1.5초씩 들려줍니다(앞뒤 35ms 페이드, Web Audio). ‘들려요’를 누르면 다음 고음으로, 처음 ‘안 들려요’를 누르면 같은 소리를 한 번 더 들려주고 다시 ‘안 들려요’면 그 아래 고음을 한계로 적습니다.</p>
<p>왜 사람마다 다른가: 나이가 들며 청력은 대개 4,000 Hz 위 고음부터 내려갑니다. 21~30세 성인은 16 kHz까지 모두 들었고 20 kHz는 52.2%만 들었으며, 61~70세는 18 kHz부터 반응이 없었다는 연구가 있습니다(Wang 등, 2021, <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8394048/" rel="noopener">PMC8394048</a>). 결과의 ‘참고 구간’은 성인 645명 연구의 60 dB 중앙값(<a href="https://acusticax.com/en/hearing-frequency-by-age/" rel="noopener">정리 표</a>, Rodríguez Valiente 2015)을 옮긴 것입니다: 20대 이하 18.5 kHz · 20~29세 18 kHz · 30~39세 16.5 kHz · 40~49세 14.5 kHz · 50~59세 12.5 kHz · 60~69세 9.5 kHz · 70~79세 9 kHz 미만.</p>
<h3>이 검사가 말할 수 없는 것</h3>
<ul>
<li>병원 청력검사(순음청력검사)가 아닙니다. 주파수별로 ‘얼마나 작은 소리까지’ 듣는지(dB)를 재지 않고, 가장 높은 고음 하나만 찾습니다.</li>
<li>폰 스피커·이어폰의 주파수 응답, 볼륨, 방 소음에 따라 1~2 kHz 달라집니다. 블루투스 이어폰(SBC)은 16 kHz 위를 잘라 보내는 경우가 있습니다.</li>
<li>한쪽 귀만, 그것도 한 번 잽니다. 좌우가 다르거나 이명·귀 먹먹함이 있으면 이비인후과에서 검사받으세요.</li>
<li>12 kHz 위는 1 kHz 오를 때마다 필요한 음량이 크게 늘어, 같은 귀도 볼륨에 따라 ‘귀 나이’가 한두 단계 달라집니다.</li>
</ul>
<p>그래서 화면에는 ‘귀 나이’ 대신 <b>고음 한계(Hz)</b>와 <b>참고 구간</b>이라고 적습니다. 마이크·카메라·위치·연락처는 쓰지 않고, 검사 결과는 서버가 아니라 이 브라우저(localStorage)에만 남습니다.</p>

<h2>2. GenRank.com 데이터</h2>
<p><b>출처: GenRank.com</b> · 측정 주 {WEEK} (이전 측정 {PREV_WEEK}, 다음 측정 {NEXT_WEEK}) · 방법론 {esc(METHOD)} · 한국 지수(language=ko). GenRank.com이 AI 6곳에 같은 질문을 하고 답변에 나온 이름을 세어 만든 ‘보청기’(products-health-hearing) 데이터입니다. 받은 응답은 그대로 <code>data/</code>에 저장해 두고 화면을 만들 때만 읽습니다.</p>
<table class="data"><thead><tr><th>쓴 GenRank.com API v2 경로</th><th>무엇에 썼나</th></tr></thead><tbody>
<tr><td><code>GET /api/v2/runs?language=ko</code></td><td>최신 완료 측정 주 확인</td></tr>
<tr><td><code>GET /api/v2/categories/products-health-hearing</code></td><td>카테고리 정보(브랜드 {D["brands_total"]}개·질문 {n_q}개)</td></tr>
<tr><td><code>GET /api/v2/categories/products-health-hearing/rankings</code></td><td>순위 40위까지·지난주 순위</td></tr>
<tr><td><code>GET /api/v2/categories/products-health-hearing/history</code></td><td>10주 순위·방법론 버전</td></tr>
<tr><td><code>GET /api/v2/categories/products-health-hearing/questions</code></td><td>질문 {n_q}개</td></tr>
<tr><td><code>GET /api/v2/categories/products-health-hearing/matrix</code></td><td>AI별 언급 수(최근 4주 96번 답)</td></tr>
<tr><td><code>GET /api/v2/questions/results?slugs=…</code></td><td>질문 4개의 답 {n_ok}편 원문·인용·개체</td></tr>
</tbody></table>
<p class="micro">‘청력검사’ {foaf}편(25회) · Hz·kHz {hz_ans}편 · dB {db_ans}편 · 보조금·지원금 {subs}편 · ‘117만/131만’ {amt}편 · ‘만 원’ 가격 {price}편 — 모두 저장한 답 원문(<code>data/answers.json</code>)에서 <code>scripts/fetch.py</code>가 정규식으로 센 값이고 <code>data/discovery.json</code>에 그대로 남아 있습니다. 뜻을 바꾸지 않기 위해 원문은 질문 페이지에서 전문을 보여 줍니다.</p>

<h2>3. 키와 갱신</h2>
<p>GenRank.com API 키는 빌드 환경변수 <code>GENRANK_API_KEY</code>(사용자 vault)에서만 읽으며 저장소·화면·<code>dist/</code> 어디에도 없습니다. <code>scripts/fetch.py</code>가 주 1회(일요일 00:00 KST 시작) 새 측정 주를 확인해 바뀐 주에만 다시 받고, <code>scripts/build.py</code>가 정적 HTML과 공유 그림을 다시 만듭니다. GitHub Actions(<code>.github/workflows/refresh.yml</code>)도 같은 순서로 매일 확인합니다.</p>
<p>응답이 없거나 느리거나 빈 경우: 화면의 ‘저장된 스냅샷 다시 읽기’가 불러오는 중 → 4초 넘으면 느림 → 실패(지난 스냅샷을 보여 준다는 안내) 순으로 알립니다. 답이 비어 있는 주는 ‘이번 주에는 저장된 답이 비어 있습니다’로 알립니다. 주소에 <code>?state=error</code>, <code>?state=slow</code>, <code>?state=empty</code>를 붙여 그 화면을 볼 수 있습니다.</p>

<h2>4. 데이터 해석 주의</h2>
<p>순위와 점수는 제품의 품질·판매량이 아니라 AI 답변에 이름이 나온 정도입니다. 점수(score)는 한 카테고리·한 주 안에서만 비교할 수 있는 값입니다. 이 사이트의 계산(편수 세기·참고 구간)은 GenRank.com의 발표가 아닙니다. GenRank.com 이용약관 3조에 따라 출처 “출처: GenRank.com”을 밝혀 쓰며, 원자료를 다시 파는 서비스가 아닙니다.</p>

<h2>5. 만든 도구</h2>
<p>만드는 일에 Claude Code(AI 코딩 도구)를 썼습니다. 글꼴은 Gowun Batang·Pretendard(둘 다 OFL)이며 이 사이트가 직접 가져다 씁니다. 그림과 파형은 코드(canvas·CSS)로 그렸습니다. 문의: 작품 저장소의 이슈.</p>
</div></main>"""
about_og = make_og("about.png", "방법·출처·한계", "어떻게 재고, 무엇을 읽었나", sub="Web Audio 고음 검사 · GenRank.com 보청기 데이터 · 출처: GenRank.com")
page(path="/about/", title="방법·출처·한계 — 몇 헤르츠",
     desc="고음 한계 검사 방법(4,000~20,000 Hz, Web Audio), 참고 연구, 검사의 한계, GenRank.com API 경로·측정 주·키 정책·갱신을 적었습니다.",
     og=about_og, root="../", body=about_body)

# ---------- 7. 개인정보 ----------
priv_body = f"""<main class="site"><div class="wrap narrow">
<p class="kicker">개인정보</p>
<h1>아무것도 보내지 않습니다</h1>
<p>이 사이트는 정적 HTML입니다. 검사 중에도, 검사 뒤에도 서버로 보내는 값이 없습니다.</p>
<ul>
<li><b>검사 결과</b>는 이 브라우저의 <code>localStorage</code>에 ‘myeot-hz:last’라는 이름 하나로만 남습니다(한계 Hz와 시각). 지우려면 브라우저의 사이트 데이터를 지우세요.</li>
<li><b>부모님께 보내기</b>는 <code>{SITE_URL}/?from=12000</code> 처럼 주소에 한계 숫자 하나를 붙입니다. 이름·연락처는 넣지 않습니다.</li>
<li>마이크·카메라·위치·연락처 권한을 요청하지 않습니다. 소리만 냅니다.</li>
<li>쿠키, 방문 통계, 광고를 쓰지 않습니다. 글꼴도 이 사이트에서 직접 내려받습니다.</li>
<li>바깥으로 가는 링크는 GenRank.com 원문과 참고 논문뿐입니다.</li>
</ul>
<p><a href="../index.html">홈으로</a></p>
</div></main>"""
priv_og = make_og("privacy.png", "개인정보", "아무것도 보내지 않습니다", sub="결과는 이 브라우저에만 · 마이크·카메라·위치 없음")
page(path="/privacy/", title="개인정보 — 몇 헤르츠", desc="몇 헤르츠는 정적 사이트로 검사 결과를 서버로 보내지 않습니다. localStorage에만 저장하고, 마이크·카메라·위치·쿠키를 쓰지 않습니다.",
     og=priv_og, root="../", body=priv_body)

# ---------- 8. 휴대전화 화면 ----------
mobile_body = f"""<main class="site"><div class="wrap wide">
<p class="kicker">휴대전화 화면</p>
<h1>390 × 844 실제 화면</h1>
<p class="micro">아래 two iframes are the live pages at 390px wide.</p>
<div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">
  <figure style="margin:0"><iframe src="{SITE_URL}/" width="390" height="844" style="border:1px solid #B7AE9C;background:#F3EFE6" title="홈 390px"></iframe><figcaption class="micro">홈</figcaption></figure>
  <figure style="margin:0"><iframe src="{SITE_URL}/hz/12000/" width="390" height="844" style="border:1px solid #B7AE9C;background:#F3EFE6" title="12,000 Hz 결과 390px"></iframe><figcaption class="micro">/hz/12000/ 결과</figcaption></figure>
</div>
</div></main>"""
mobile_body = mobile_body.replace("아래 two iframes are the live pages at 390px wide.", "아래 두 iframe은 이 사이트의 실제 페이지를 390px 폭으로 띄운 것입니다.")
page(path="/mobile/", title="휴대전화 화면 (390 × 844) — 몇 헤르츠", desc="몇 헤르츠 홈과 12,000 Hz 결과 페이지를 390px 폭에서 확인하는 화면입니다.",
     og="og/home.png", root="../", body=mobile_body)

# ---------- 8-1. 390px 캡처용 (noindex, 렌더링 도구) ----------
shot_html = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex"><title>390 shot</title>
<style>html,body{margin:0;padding:0;background:#F3EFE6}.row{display:flex;gap:16px;align-items:flex-start;padding:0}iframe{border:1px solid #B7AE9C;display:block;background:#F3EFE6}</style></head>
<body><div class="row"><iframe src="/?nosave=1" width="390" height="844" title="home"></iframe><iframe src="/hz/12000/" width="390" height="844" title="hz"></iframe></div></body></html>"""
write_file("/mobile/shot.html", shot_html)

# ---------- 9. 404 ----------
write_file("/404.html", head(title="찾는 쪽이 없습니다 — 몇 헤르츠", desc="주소가 바뀌었거나 없는 쪽입니다.", path="/404.html", og="og/home.png", root="/", noindex=True) + f"""<main class="site"><div class="wrap narrow">
<p class="kicker">404</p>
<h1>이 주소에는 쪽이 없습니다</h1>
<p>주소를 잘못 적었거나, 쪽이 옮겨졌습니다. 검사는 홈에서 바로 할 수 있습니다.</p>
<div class="btn-row"><a class="btn" href="/index.html">홈에서 고음 한계 재기</a><a class="btn ghost" href="/category/index.html">보청기 순위 보기</a></div>
</div></main>""" + FOOTER.replace("{root}", "/").replace("{week}", WEEK).replace("{method}", esc(METHOD)))

# ---------- 10. robots / sitemap ----------
write_file("/robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE_URL)

urls = ["/", "/category/", "/about/", "/privacy/", "/mobile/"]
urls += [f"/q/{q['slug']}/" for q in QUESTIONS]
urls += [f"/brand/{brand_slug(r)}/" for r in RANKINGS]
urls += [f"/hz/{hz}/" for hz in FREQS]
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u in urls:
    sm.append(f"  <url><loc>{SITE_URL}{u}</loc><lastmod>{WEEK}</lastmod></url>")
sm.append("</urlset>")
write_file("/sitemap.xml", "\n".join(sm) + "\n")

# ---------- 11. static 복사 ----------
os.makedirs("dist/static", exist_ok=True)
for n in ("style.css", "app.js", "favicon.svg"):
    if os.path.exists("static/" + n):
        shutil.copy("static/" + n, "dist/static/" + n)
if os.path.exists("static/mobile-390.png"):
    shutil.copy("static/mobile-390.png", "dist/static/mobile-390.png")
if os.path.exists("static/demo.mp4"):
    shutil.copy("static/demo.mp4", "dist/demo.mp4")
# data 복사 (화면의 ‘다시 읽기’가 읽는 discovery.json 포함)
os.makedirs("dist/data", exist_ok=True)
for n in ("snapshot.json", "discovery.json", "answers.json"):
    shutil.copy("data/" + n, "dist/data/" + n)

print("built:", len(urls), "urls | og images:", len(os.listdir("dist/og")) if os.path.isdir("dist/og") else 0)
print("home:", os.path.getsize("dist/index.html"), "bytes")
