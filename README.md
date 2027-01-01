# 몇 헤르츠 — 부모님은 몇 Hz부터 안 들리는가

이어폰을 끼고 **60초** 만에 4,000 Hz→20,000 Hz 고음 한계를 재는 정적 웹앱입니다. 검사에서 나온 한계(Hz)를 열쇠로 GenRank.com의 ‘보청기’ AI 답 24편·보청기 순위를 다시 세어 **보청기 상담 카드**를 바로 만듭니다.

- **사이트**: https://myeot-hz.deed.page/
- **시연 영상**: https://myeot-hz.deed.page/demo.mp4 (91초 · 1280×720 · H.264/AAC · 홈에 `<video>` 내장, 유튜브 업로드 없음)
- **저장소**: https://github.com/qkrdudtls3024-hub/myeot-hz (Public · main)
- **데이터 출처**: GenRank.com API v2 · **2026-12-27 측정 주** · 방법론 7.3 · 한국 지수(language=ko) · 출처: GenRank.com
- **GenRank.com 보청기 카테고리**: https://www.genrank.com/ko-kr/c/products-health-hearing
- **반응형 스타일**: `static/style.css` — `@media (max-width: 768px)`(297행) · `@media (max-width: 480px)`(316행) · 390×844 실제 캡처 `docs/screens/13-mobile-390.png`
- **오류·빈 결과·느린 응답 체험 링크**: https://myeot-hz.deed.page/?state=empty · https://myeot-hz.deed.page/?state=slow · https://myeot-hz.deed.page/?state=error (아래 2절)

![홈](docs/screens/01-home.jpg)

---

## 1. 쓴 GenRank.com API 경로 (전부)

실제 호출은 **`scripts/fetch.py`** 한 파일이 합니다. 베이스 주소는 `BASE = "https://www.genrank.com/api/v2"`(fetch.py **21행**)이고, `genrank()`(**65–75행**)가 `Authorization: Bearer <환경변수 GENRANK_API_KEY>` · `Accept: application/json`으로 요청한 뒤 호출 사이 **2.2초**(74행)를 쉽니다(분당 30건 한도). 키는 환경변수에서만 읽고 저장소·화면·`dist/`에는 없습니다.

| # | 메서드 · 전체 요청 URL | fetch.py 호출 줄 | 저장 파일 |
|---|---|---|---|
| 1 | `GET https://www.genrank.com/api/v2/runs?language=ko&weeks=8` | 86행 `/runs?language=ko&weeks=8` | `data/snapshot.json` → `latest_run`, `week_start` |
| 2 | `GET https://www.genrank.com/api/v2/categories/products-health-hearing` | 96행 `/categories/products-health-hearing` | `data/snapshot.json` → `category`, `ancestors`, `rollup` |
| 3 | `GET https://www.genrank.com/api/v2/categories/products-health-hearing/rankings?limit=100` | 101행 `…/rankings?limit=100` | `data/snapshot.json` → `rankings`(40위), `rankings_total`, `previous_week`, `methodology_version` |
| 4 | `GET https://www.genrank.com/api/v2/categories/products-health-hearing/questions?limit=20` | 108행 `…/questions?limit=20` | `data/snapshot.json` → `questions`(질문 4개) |
| 5 | `GET https://www.genrank.com/api/v2/categories/products-health-hearing/history?weeks=10&top=20` | 111행 `…/history?weeks=10&top=20` | `data/snapshot.json` → `history`(10주 순위·방법론) |
| 6 | `GET https://www.genrank.com/api/v2/categories/products-health-hearing/matrix?limit=20` | 119행 `…/matrix?limit=20` | `data/snapshot.json` → `matrix`, `models`(AI 6곳) |
| 7 | `GET https://www.genrank.com/api/v2/questions/results?slugs=health-hearing-best-general,health-hearing-best-general-2,health-hearing-best-general-3,health-hearing-transactional-general` | 130행 `/questions/results?slugs=…` | `data/answers.json` → 답 24편 원문·인용·개체, `data/discovery.json` → 정규식으로 센 발견 숫자 |

```python
# scripts/fetch.py 발췌 (21, 65–75, 86–130행)
BASE = "https://www.genrank.com/api/v2"

def genrank(path_q):
    url = f"{BASE}/{path_q}"
    if "language=" not in url:
        url += ("&" if "?" in url else "?") + "language=ko"
    key = os.environ.get("GENRANK_API_KEY", "")
    data, headers = get_json(url, {"Authorization": "Bearer " + key, "Accept": "application/json"})
    time.sleep(2.2)
    return data, headers

runs, hdr      = genrank("/runs?language=ko&weeks=8")
cat, _         = genrank(f"/categories/{CATEGORY}")
rankings, _    = genrank(f"/categories/{CATEGORY}/rankings?limit=100")
questions, _   = genrank(f"/categories/{CATEGORY}/questions?limit=20")
history, _     = genrank(f"/categories/{CATEGORY}/history?weeks={HISTORY_WEEKS}&top={HISTORY_TOP}")
matrix, _      = genrank(f"/categories/{CATEGORY}/matrix?limit=20")
bulk, _        = genrank("/questions/results?slugs=" + ",".join(urllib.parse.quote(s) for s in slugs))
```

**호출 흐름과 `snapshot.json` 갱신 구조**

```
GenRank.com API v2 (https://www.genrank.com/api/v2/…, 위 7개 경로)
        │  scripts/fetch.py  (주 1회 또는 수동 실행, 키는 환경변수 GENRANK_API_KEY)
        ▼
data/snapshot.json  ·  data/answers.json  ·  data/discovery.json     ← 응답을 그대로 저장
        │  scripts/build.py  (빌드 때마다 다시 계산, API 호출 없음)
        ▼
dist/index.html · dist/hz/{hz}/index.html · dist/data/advice.json    ← 정적 HTML(57쪽)
        │  방문자 브라우저는 GenRank.com API를 부르지 않고 저장된 data/discovery.json만 다시 읽음
        ▼
state=empty | slow | error 처리 (2절) — 새 주가 나오면 scripts/fetch.py → build.py → subset_fonts.py가
        data/·dist/를 갱신하고 .github/workflows/refresh.yml(매주 토 16:00 UTC = 일 01:00 KST, workflow_dispatch 수동)
        이 바뀐 data/·dist/를 커밋·푸시한다. 화면에는 측정 주 2026-12-27 · 이전 주 · 다음 측정 주 2027-01-03을 적는다.
```

`fetch.py`는 `/runs`로 최신 **완료** 측정 주(`status=completed`, `scope=national`, `language=ko`)를 먼저 확인한 뒤 그 주의 데이터를 받아 `data/` 세 파일을 덮어쓰고, `build.py`가 `dist/` 전체(HTML 57쪽·og 56장·sitemap·robots·`dist/data/advice.json`)를 다시 만듭니다.

---

## 2. 빈 결과 · 느린 응답 · API 오류 · 소리 불가 안내 (체험 링크 · 스크린샷 · 코드)

화면의 숫자는 저장된 스냅샷(`data/discovery.json`·`data/snapshot.json`)에서만 옵니다. ‘저장된 스냅샷 다시 읽기’의 상태를 **화면 맨 위 띠 `#state-banner`**와 **근거 절의 상태 줄 `#data-status`** 두 곳에 알리고, 주소 끝에 `?state=`를 붙이면 그 화면을 바로 볼 수 있습니다.

| 상태 | 체험 링크 | 화면에 뜨는 문구(그대로) | 스크린샷 |
|---|---|---|---|
| 빈 결과 | https://myeot-hz.deed.page/?state=empty | “빈 결과 — 이번 주에는 저장된 AI 답이 비어 있습니다. 질문 목록과 순위는 지난주 스냅샷을 보고 있습니다.” (답변 목록 `#answers-list`를 안내 `#answers-empty`로 대체) | `docs/screens/14-state-empty.png` |
| 느린 응답 | https://myeot-hz.deed.page/?state=slow | “느린 응답 — 저장된 스냅샷 다시 읽기가 4초를 넘었습니다. 연결이 느린 것 같습니다. 잠시만 더 기다려 주세요…” (4초 경과 시) | `docs/screens/15-state-slow.png` |
| API 오류 | https://myeot-hz.deed.page/?state=error | “API 오류 — 새 데이터를 받지 못했습니다. 지금 보이는 숫자는 빌드할 때 저장한 2026-12-27 주 스냅샷입니다. [다시 읽기]” | `docs/screens/16-state-error.png` · `12-state-error.jpg` |
| 소리를 낼 수 없음 | (Web Audio 없는 브라우저) | “이 브라우저에서는 소리를 낼 수 없습니다. 최신 크롬·사파리·엣지에서 열어 주세요.” → 대신 [소리 없이 바로 보기](#quick)로 같은 상담 카드, 4,000 Hz마저 안 들리면 “이어폰·볼륨 확인, 이비인후과 청력검사” 안내 | `static/app.js` 36·177행 |

- 문구는 **`static/app.js` 한 곳**에 있습니다: `STATE_TEXT`(**370–374행**) · `setBanner()`(**381–388행**) · `loadData()`(**389–425행**). `loadData()`가 `fetch("data/discovery.json", {cache:"no-store"})`를 부르고 4초 타이머(`setTimeout`, 399행)로 느림을 표시합니다. `?state=error`는 400ms 뒤 거부를 흉내 내고, `?state=slow`는 9초 뒤 응답합니다.
- `#state-banner`·`#data-status`·`#answers-empty`·`data/discovery.json`은 모두 **첫 HTML(정적)과 `dist/`**에 들어 있어 브라우저 없이 소스로도 확인할 수 있습니다.
- 4,000 Hz마저 ‘안 들려요’인 경우의 대체 안내(귀 질환 아님·이어폰·볼륨 확인·이비인후과 청력검사)는 `app.js` `renderResult()`와 상담 카드 0 Hz(`4,000 Hz 미만`)에 들어 있습니다.
- 휴대전화: 320~1440px 반응형 · 390×844 실제 화면 캡처(`/mobile/`·`docs/screens/13-mobile-390.png`·`static/mobile-390.png`) · 버튼 높이 50px 이상 · 가로 넘침 0.

---

## 3. 첫 화면과 화면 구성 (v3 — 이어폰 끼고 바로 재는 체험 도구)

첫 화면은 **제목 1줄 + 빨간 검사 버튼 + 보조 버튼**만 두고, 그 아래에 검사 패널이 바로 이어집니다.

1. **히어로(첫 화면)** — `부모님은 몇 Hz부터 안 들리는가` 한 줄 + **[이어폰 끼고 60초 검사 시작]**(빨간 버튼, 높이 64px, `#cta-start`) + **[소리 없이 바로 보기]**(보조 버튼, `#cta-quick`). 긴 소개 문장·발견 헤드라인 박스·AI 비교표는 첫 화면에서 내렸습니다.
2. **검사 패널 `#test`** — 히어로 바로 아래. 이어폰·볼륨 50%·[검사 시작] 안내 3줄과 [검사 시작 — 4,000 Hz부터]. 검사 중에는 주파수·파형·[들려요]/[안 들려요], 결과에는 고음 한계(Hz)·참고 구간·주파수별 표·맞춤 상담 카드·[부모님께 보내기]/[결과 문장 복사]/[상담 카드 인쇄]/[3개월 뒤 다시 (.ics)].
3. **소리 없이 바로 보기 `#quick`** — 빠른 상황 버튼 3개(`부모님 8,000 Hz` · `나 14,000 Hz` · `TV 크게 — 4,000 Hz 이하`). 누르면 그 한계의 상담 카드가 열립니다(카드 9장은 첫 HTML에 정적으로 들어 있고 누르기 전에는 `hidden`).
4. **다시 찾아올 이유 `#return`** — ① 지난 검사 저장·비교(`localStorage` `myeot-hz:history` 최대 12회, 몇 Hz 달라졌는지) ② 3개월 뒤 다시 재기(`.ics`) ③ 매주 새 측정 주 자동 갱신(`.github/workflows/refresh.yml`, 다음 주 2027-01-03) + 부모님 비교 링크 `?from=12000`.
5. **근거 `#answers`** — ‘청력검사’ 14편(25회) vs Hz 0편, 질문 4개 원문 링크 표. **AI 6곳별 비교표와 발견 숫자(1~4위 10주 고착 등)는 접이식 `<details>`**(`#ai6`, `#headline`) 안에 넣어 보조 근거로 내렸습니다.
6. **보청기 순위 `#ranking`(상위 6개 카드) · GenRank.com 연결 `#genrank` · 검사 뒤 할 세 가지 `#next` · 상태 안내 `#states` · 개별 주소 `#urls` · 시연 영상 `#demo` · 휴대전화 `#mobile`**.

### 맞춤 상담 카드(`advice_card`) 구성

- 눈에 먼저 보이는 것: **① 이 한계를 AI에 물으면**(그 한계를 숫자로 말한 답 0/N편 · ‘청력검사’ · ‘보조금·지원금’ · ‘만 원’ 가격 편수, 상황별 부분집계 TV 5편/부모님 9편/전체 24편, 질문 원문 링크) · **② 보조금 확인 포인트**(국민건강보험공단 15위, 지난주 24위, `/ko-kr/e/nhis`) · **③ 상담 때 물어볼 세 가지**.
- **접이식 [GenRank.com 근거 더 보기]**: AI 6곳별 검증표(Claude·GPT 청력검사 4/4, 구글 AI 개요·네이버 AI 탭 1/4, Hz 0/4)와 상위 브랜드 GenRank 순위·AI 답 24편 언급 편수·`/ko-kr/e/{slug}` 원문 링크. 9개 한계대(0·4,000·8,000·10,000·12,000·14,000·16,000·18,000·20,000 Hz)가 홈 첫 HTML과 `/hz/{hz}/` 8쪽에 정적으로 있고, 빌드 때 `data/answers.json`·`data/snapshot.json`에서 다시 계산한 결과가 `dist/data/advice.json`에도 저장됩니다.
- 모든 숫자 옆에 측정 주 `2026-12-27 주`와 `출처: GenRank.com`을 적고, 질문·브랜드·카테고리 원문으로 가는 링크(`genrank.com/ko-kr/q/…`, `/ko-kr/e/…`, `/ko-kr/c/products-health-hearing`)를 글자로 보이는 주소로 답니다.

| 화면 | 파일 |
|---|---|
| 홈 첫 화면 (제목 1줄 + 검사 버튼 2개 + 검사 패널) | `docs/screens/01-home.jpg` |
| 소리 없이 바로 보기 — 빠른 상황 버튼 + 8,000 Hz 상담 카드 | `docs/screens/02-quick-advice.jpg` |
| 검사 중(12,000 Hz) · 결과 — 고음 한계 + 상담 카드 | `docs/screens/03-test-12000hz.jpg`, `04-result-advice.jpg` |
| 결과 뒤 할 일(보내기·상담 카드 인쇄·.ics) | `docs/screens/05-result-actions.jpg` |
| GenRank.com 근거(질문 4개·접이식 비교표) · 보청기 순위 | `docs/screens/06-findings.jpg`, `07-ranking.jpg` |
| 카테고리 · 질문 · 결과 주소 `/hz/12000/` · 받은 사람 화면 | `docs/screens/08-category.jpg`, `09-question.jpg`, `10-hz-12000.jpg`, `11-from-parent.jpg` |
| 오류 화면 · 빈 결과 · 느린 응답 | `docs/screens/16-state-error.png`, `14-state-empty.png`, `15-state-slow.png` (구 `12-state-error.jpg`) |
| **휴대전화 390×844 실제 화면** | `docs/screens/13-mobile-390.png` (실제 크롬 390px 캡처 · `/mobile/` iframe) |

---

## 4. 고음 한계 검사 (핵심 기능)

1. 이어폰·헤드폰을 끼우고 폰 미디어 볼륨 50%에서 [검사 시작]. **4,000 · 8,000 · 10,000 · 12,000 · 14,000 · 16,000 · 18,000 · 20,000 Hz** 사인파 8개를 1.5초씩(앞뒤 35ms 페이드, Web Audio) 들려줍니다.
2. [들려요]를 누르면 다음 고음으로, 처음 [안 들려요]를 누르면 같은 소리를 한 번 더 들려주고 다시 ‘안 들려요’면 그 아래 고음을 한계로 적습니다.
3. 소리는 한 번에 1.5초, 8개·1분. 서버로 보내는 값은 없고 결과는 `localStorage`(`myeot-hz:last`, `myeot-hz:history` 최대 12회)에만 남습니다. 마이크·카메라·위치 권한 없음.
4. 참고 구간(성인 645명, 60 dB 중앙값; Rodríguez Valiente 2015, <https://acusticax.com/en/hearing-frequency-by-age/>)과 Wang 등 2021(<https://pmc.ncbi.nlm.nih.gov/articles/PMC8394048/>). 병원 청력검사(주파수별 dB)가 아니며 기기·볼륨·소음에 따라 1~2 kHz 달라진다고 화면·상담 카드마다 적습니다.

---

## 5. GenRank.com 데이터에서 찾은 것 (2026-12-27 주)

‘보청기’ 질문 4개 × AI 6곳 = **답 24편** 전부에서 정규식으로 센 값입니다. 계산은 `scripts/fetch.py`, 결과는 `data/discovery.json`, 화면 계산은 `scripts/build.py`.

- **14편(25번)** 이 ‘청력검사’(또는 ‘청각검사’)를 말합니다. AI별: Claude Haiku 5.5 4/4 · GPT-6 Luna 4/4 · Gemini 3.5 Flash-Lite 2/4 · Naver AI Briefing 2/4 · Google AI Overviews 1/4 · Naver AI Tab 1/4.
- **0편** 이 **Hz·kHz 숫자**를 말합니다(dB 숫자 1편). **11편**이 보조금·지원금·급여를 말하고 그중 **4편**이 ‘117만 9천 원’~‘131만 원’을 적습니다. **7편**이 가격을 ‘만 원’으로 적습니다.
- 순위: **1 Phonak · 2 Oticon · 3 Signia · 4 Starkey · 5 Widex · 6 벨톤**(193개 중 상위). 1~4위는 2026-10-25 주부터 10주 동안 자리가 그대로입니다. 국민건강보험공단이 지난주 24위 → 이번 주 15위. 시그니아 퓨어 C&G 3AX 145→28위.
- 상황별 부분집계: TV를 언급한 AI 답 5편은 **5/5편**이 보조금·지원금을 말함. 부모님을 언급한 AI 답 9편은 청력검사 7/9 · 보조금 7/9 · 가격 3/9. AI 답 24편 중 ‘시험 착용·체험’ 9편 · ‘충전식·배터리’ 20편 · ‘피팅·조절’ 15편.

---

## 6. 개별 주소 (라이브)

모두 정적 HTML, 페이지마다 고유한 `<title>`·`<meta name="description">`·`og:image`(1200×630, 200 응답)를 가집니다. `sitemap.xml`에 57개 주소, `<title>` 중복 0.

- https://myeot-hz.deed.page/ — 홈 (검사 · 한계별 상담 카드 · 근거)
- https://myeot-hz.deed.page/q/health-hearing-best-general/ — 질문 ‘보청기 브랜드 순위 알려줘’ (AI 답 6편 전문)
- https://myeot-hz.deed.page/q/health-hearing-best-general-2/ · /q/health-hearing-best-general-3/ · /q/health-hearing-transactional-general/
- https://myeot-hz.deed.page/brand/phonak/ — Phonak 1위 (40쪽: `/brand/{slug}/`)
- https://myeot-hz.deed.page/brand/nhis/ — 국민건강보험공단 15위
- https://myeot-hz.deed.page/hz/12000/ — 고음 한계 12,000 Hz 결과 + 맞춤 상담 카드 (8쪽: `/hz/{freq}/`)
- https://myeot-hz.deed.page/hz/8000/ · https://myeot-hz.deed.page/hz/4000/
- https://myeot-hz.deed.page/category/ — 순위 40위 + matrix
- https://myeot-hz.deed.page/mobile/ — 390×844 화면 (iframe) · https://myeot-hz.deed.page/about/ · /privacy/ · /sitemap.xml · /robots.txt
- https://myeot-hz.deed.page/?state=empty · /?state=slow · /?state=error

---

## 7. 반응형과 디자인 (디자인과 만듦새)

- 스타일은 **`static/style.css` 한 파일**(배포 `/static/style.css`)이며 `dist/`에 복사됩니다. 홈 `<head>`가 `<link rel="stylesheet" href="static/style.css?v=…">`로 불러옵니다.
- 명시적 반응형 규칙: **`@media (max-width: 768px)`(297행)** — `.hero-slim` 여백·`.cta-stack` 전체 폭, CTA 1열, 상담 카드 그리드 1열, 빠른 버튼 1열, 표 가로 스크롤 · **`@media (max-width: 480px)`(316행)** — `html{font-size:16px}`, 검사 버튼 높이 60px·보조 버튼 46px, `h1 1.82rem`(히어로 1.7rem), `details summary` 축소, 상태 띠 패딩 축소, 브랜드 카드 1열.
- v3 시각 계층: 종이색(`#F3EFE6`)·먹색(`#16191C`)·붉은 한계선(`#C0382C`) 하나, 제목은 Gowun Batang·본문은 Pretendard(둘 다 부분집합 woff2). 첫 화면은 제목 1줄 → 빨간 주 버튼(64px) → 회색 보조 버튼(44px) 순서로 시선이 한 줄로 흐르고, 근거 표·비교표는 `<details>` 접이식(＋/－ 표시)으로 내렸습니다(`.hero-slim` 197–208행 · `details summary` 212–219행).
- 390×844 실제 Chrome 캡처: 홈·`/mobile/` iframe·`docs/screens/13-mobile-390.png`·`static/mobile-390.png`(800×846, 두 화면 나란히). 1920×945 데스크톱 캡처 13장 + 상태 화면 3장.

---

## 8. 실행 방법

Node.js 없이 **Python 3.10+** 만 씁니다. 화면에 들어 있는 데이터는 저장된 스냅샷이라 **키 없이도** 빌드됩니다.

```bash
# 1) (선택) 새 측정 주 받기 — 키는 환경변수로만
GENRANK_API_KEY=<발급받은_키> python3 scripts/fetch.py      # data/*.json 갱신 (분당 30건 → 호출 사이 2.2초)

# 2) 정적 사이트 빌드 (dist/ — HTML 57쪽 + og 56장 + sitemap/robots + dist/data/advice.json)
python3 scripts/build.py

# 3) 웹 글꼴 부분집합 (원본 22MB → 0.4MB, woff2)
python3 scripts/subset_fonts.py

# 4) 로컬에서 보기
python3 -m http.server 8080 -d dist   # http://localhost:8080
```

필요한 패키지: `Pillow`(og 그림) · `fonttools` · `brotli`(글꼴 부분집합). `fetch.py`는 표준 라이브러리만 씁니다.

### 주간 갱신

- `scripts/fetch.py`가 `/runs`로 최신 완료 주를 보고 그 주의 보청기 데이터를 다시 받아 `data/`에 씁니다. `scripts/build.py`가 화면과 `og/`·`sitemap.xml`·`advice.json`을 다시 만듭니다.
- `.github/workflows/refresh.yml`이 **매주 토요일 16:00 UTC(= 일요일 01:00 KST)** 에 같은 순서를 돌리고 `data/`·`dist/`가 바뀌면 커밋합니다(`workflow_dispatch` 수동 실행 가능). 저장소 Secrets에 `GENRANK_API_KEY`를 넣으면 동작합니다.
- 새 측정 주는 일요일 00:00 KST에 시작합니다. 화면에는 측정 주·이전 측정 주·다음 측정 주(2027-01-03)를 표시합니다.

---

## 9. API 키와 안정성

- **키는 환경변수 `GENRANK_API_KEY`에서만** 읽습니다. 저장소·`data/`·`dist/`·화면 어디에도 실제 키 값이 없습니다(저장소 전체에서 키 접두사 패턴 0건). 빌드는 키를 쓰지 않습니다.
- **빈 결과 · 느린 응답 · API 오류 · 소리 불가**: 2절 표와 같습니다(`?state=empty|slow|error`, `#state-banner`·`#data-status`, `app.js` 370–425행).
- **개인정보**: 서버 없음, 쿠키·분석 없음, 결과는 `localStorage`의 `myeot-hz:last`·`myeot-hz:history`만. 마이크·카메라·위치 권한 없음.

---

## 10. 저장소 구조

```
scripts/fetch.py          GenRank.com API v2 → data/ (키는 환경변수, API 경로는 1절)
scripts/build.py          data/ → dist/ (HTML 57쪽 · og 56장 · sitemap · robots · advice.json)
scripts/subset_fonts.py   글꼴 부분집합 → dist/static/fonts/*.woff2
scripts/make_video.py     시연 영상(실제 화면 캡처 + PIL 프레임 → ffmpeg)
scripts/deed_upload.py    deed.page manifest 업로드(토큰은 로컬 .config에서만)
data/snapshot.json        카테고리·순위 40·질문 4·10주 기록·matrix
data/answers.json         답 24편 원문·인용·개체
data/discovery.json       발견 숫자
static/style.css          스타일 하나 — 반응형 @media (max-width: 768px) 297행 · (max-width: 480px) 316행
static/app.js             검사·저장·상담 카드·빠른 버튼·상태 띠(370–425행)
static/                   favicon.svg · mobile-390.png · demo.mp4 · fonts/
docs/screens/             화면 캡처 13장 + 상태 화면 3장(14~16)
dist/                     배포 산출물 (deed.page에 게시) · dist/data/advice.json 포함
.github/workflows/refresh.yml
```

## 만든 도구 · 자료

- **AI 코딩 도구**: Claude Code — 설계 검토, 코드, 문구, 화면 캡처 확인, 시연 영상 프레임.
- **자료**: GenRank.com API v2(출처: GenRank.com) · Rodríguez Valiente(2015) 중앙값 정리 표 · Wang 등(2021) PMC8394048.
- **글꼴**: Gowun Batang, Pretendard (SIL OFL) — 부분집합으로 저장소에 포함.
- 그림·파형·og 그림은 코드(CSS·canvas·PIL)로 만들었고, 외부 이미지·음원은 쓰지 않았습니다(영상의 고음 두 개는 코드로 합성).
