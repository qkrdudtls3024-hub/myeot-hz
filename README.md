# 몇 헤르츠 — AI가 1위로 뽑은 보청기, 부모님은 몇 Hz부터 안 들리는가

- **사이트**: https://myeot-hz.deed.page/
- **시연 영상**: https://myeot-hz.deed.page/demo.mp4 (91초 · 1280×720 · H.264 · 소리 포함, 홈에 `<video>` 내장)
- **데이터 출처**: GenRank.com API v2 · **2026-12-27 측정 주** · 방법론 7.3 · 한국 지수(language=ko)
- **GenRank.com 보청기 카테고리**: https://www.genrank.com/ko-kr/c/products-health-hearing
- **반응형 스타일**: `static/style.css` — `@media (max-width: 768px)`(273행) · `@media (max-width: 480px)`(290행)

> 부모님 댁 TV 볼륨이 커진 걸 느낀 자녀가, 보청기를 알아보기 전날 밤에 엽니다.
> 이어폰을 끼고 **[이어폰 끼고 60초 검사 시작]**을 누르면 폰이 4,000 Hz부터 20,000 Hz까지 고음을 하나씩 올려 보내고,
> 마지막으로 들린 곳(고음 한계)을 알려 줍니다. 그 한계를 **GenRank.com의 보청기 순위·AI 답 24편과 엮어 “이 한계에 맞춘 상담 카드 & AI 답변 검증”**을 바로 만듭니다.

![홈](docs/screens/01-home.jpg)

## 무엇을 하는 서비스인가

1. **첫 화면에서 1초 안에 누르는 두 버튼** — `[이어폰 끼고 60초 검사 시작]`(검사 패널로 이동) · `[소리 없이 데이터로 바로 보기]`(빠른 상황 버튼: 부모님 8,000 Hz / 나 14,000 Hz / TV 크게 — 4,000 Hz 이하). 이어폰 없이도 누르면 그 한계의 상담 카드가 바로 열립니다.
2. **폰이 청력검사기가 됩니다 (Web Audio).** 4,000 · 8,000 · 10,000 · 12,000 · 14,000 · 16,000 · 18,000 · 20,000 Hz 사인파를 1.5초씩 들려주고, [들려요]/[안 들려요]로 고음 한계를 찾습니다. 처음 ‘안 들려요’는 같은 소리를 한 번 더 들려주고 확인합니다. 소리는 8개·1분, 서버로 보내는 값은 없습니다.
3. **고음 한계 ↔ GenRank.com 데이터 결합 — 맞춤 상담 카드 & AI 답변 검증** (아래 참고): 사용자의 한계(Hz)를 열쇠로, 실제 `data/answers.json`·`data/snapshot.json` 응답을 다시 세어 ① 이 한계를 숫자로 말한 AI 답 ② 상황(TV·부모님) 답에서 ‘청력검사·보조금·가격’ 언급 편수 ③ AI 6곳별 검증표 ④ 상위 브랜드 GenRank 순위·AI 답 24편 언급 편수·원문 링크 ⑤ 보조금 확인 포인트 ⑥ 물어볼 세 가지를 즉시 산출합니다. 한계대 9장(0·4,000·8,000·10,000·12,000·14,000·16,000·18,000·20,000 Hz)이 홈 첫 HTML에 정적으로 들어 있고, 같은 카드가 `/hz/{hz}/` 8쪽에도 붙습니다.
4. **뉴스급 발견 헤드라인 박스** — 홈 상단에 `data/discovery.json` 실측값만: ‘청력검사’ **14편(25회)** vs **Hz 숫자 0편** · AI별 격차(Claude·GPT 4/4 vs 구글 AI 개요·네이버 AI 탭 1/4) · 1~4위 10주 고착 vs 국민건강보험공단 24→15위·시그니아 퓨어 C&G 3AX 145→28위.
5. **다시 찾아올 이유 3종 + 부모님 비교** — ① 지난 검사 저장·비교(`localStorage`, `myeot-hz:history`에서 지난 한계와 몇 Hz 달라졌는지) ② 3개월 뒤 다시(`.ics`) ③ 매주 일요일 새 측정 주 자동 갱신(`.github/workflows/refresh.yml`, 다음 측정 주 2027-01-03) + 부모님 비교 링크(`?from=12000` → 받은 분이 자기 폰에서 검사하면 두 한계를 나란히).
6. **GenRank.com 원문 링크를 데이터 옆에 직접 노출** — 홈 첫 HTML에 질문 4개 `/ko-kr/q/{slug}`, 상위 브랜드 6개 `/ko-kr/e/{slug}`, 카테고리 `/ko-kr/c/products-health-hearing` 주소를 글자로 보이는 하이퍼링크(`genrank.com/ko-kr/...`)로 달고, 모든 곳에 `2026-12-27 주`를 적습니다.

| 화면 | 파일 |
|---|---|
| 홈 첫 화면 (CTA·뉴스 발견 박스) | `docs/screens/01-home.jpg` |
| 소리 없이 바로 보기 — 빠른 상황 버튼 + 8,000 Hz 상담 카드 | `docs/screens/02-quick-advice.jpg` |
| 검사 중(12,000 Hz) | `docs/screens/03-test-12000hz.jpg` |
| 결과 — 고음 한계 + 맞춤 상담 카드 | `docs/screens/04-result-advice.jpg` |
| 결과 뒤 할 일(보내기·상담 카드·.ics) | `docs/screens/05-result-actions.jpg` |
| 발견 숫자 · 질문별 GenRank 원문 표 | `docs/screens/06-findings.jpg` |
| 브랜드 카드 · 순위 (GenRank 원문 링크) | `docs/screens/07-ranking.jpg` |
| 카테고리(순위 40위·matrix) · 질문 페이지 | `docs/screens/08-category.jpg`, `09-question.jpg` |
| 결과 주소 `/hz/12000/` (맞춤 상담 카드 포함) | `docs/screens/10-hz-12000.jpg` |
| 받은 사람 화면(`?from=8000`) · 오류 안내(`?state=error`) | `docs/screens/11-from-parent.jpg`, `12-state-error.jpg` |
| **휴대전화 390×844 실제 화면** | `docs/screens/13-mobile-390.png` (실크롬 390px 캡처 · `/mobile/` iframe) |

## 데이터에서 찾은 것 (2026-12-27 주 · GenRank.com)

‘보청기’ 질문 4개 × AI 6곳 = **답 24편** 전부에서 정규식으로 센 값입니다. 계산은 `scripts/fetch.py`, 결과는 `data/discovery.json`.

- **14편(25번)** 이 ‘청력검사’(또는 ‘청각검사’)를 말합니다.
  - AI별: Claude Haiku 5.5 4/4 · GPT-6 Luna 4/4 · Gemini 3.5 Flash-Lite 2/4 · Naver AI Briefing 2/4 · Google AI Overviews 1/4 · Naver AI Tab 1/4
  - 질문별: 보청기 브랜드 순위 4/6 · 부모님께 해드리기 좋은 보청기 5/6 · 티 안 나는 초소형 보청기 3/6 · 가성비 좋은 충전식 보청기 2/6
- **0편** 이 **Hz·kHz 숫자**를 말합니다. dB 숫자를 말한 답은 1편(‘경도 26~40 dB’).
- **11편** 이 보조금·지원금·급여를 말하고, 그중 **4편**이 ‘117만 9천 원’~‘131만 원’을 숫자로 적습니다.
- **7편** 이 가격을 ‘만 원’으로 적습니다(포낙 루미티 L30 약 99만 원, 오티콘 F300 약 99만 원, 스타키 제네시스 AI 16 약 98만 원, 한쪽 기준).
- 순위: **1 Phonak · 2 Oticon · 3 Signia · 4 Starkey · 5 Widex · 6 벨톤** (193개 중 상위). **1~4위는 2026-10-25 주부터 10주 동안 한 번도 자리가 바뀌지 않았습니다.** 국민건강보험공단이 지난주 24위 → 이번 주 15위(보조금 기관이 브랜드처럼 오릅니다). 시그니아 퓨어 C&G 3AX 145위 → 28위.
- 상황별 부분집계(상담 카드 ①): TV를 언급한 AI 답 5편은 **5/5편 모두** 보조금·지원금을 말함. 부모님을 언급한 AI 답 9편은 청력검사 7/9 · 보조금 7/9 · 가격 3/9. AI 답 24편 중 ‘시험 착용·체험’ 9편, ‘충전식·배터리’ 20편, ‘피팅·조절’ 15편.

## 고음 한계 ↔ GenRank.com 데이터 결합 (`dist/data/advice.json`)

`scripts/build.py`의 `build_advice()`가 `data/answers.json`·`data/snapshot.json`·질문 목록을 읽어 빌드 때마다 다시 계산합니다(손으로 적은 숫자 없음). 결과는 `dist/data/advice.json`에 저장되고 홈·`/hz/{hz}/`에 정적 HTML로 박힙니다.

| 한계대 | 참고 구간 | 묶어서 세는 AI 답 (상황) |
|---|---|---|
| 4,000 Hz 미만 · 4,000 Hz | 말소리 고음의 경계 | TV를 언급한 답 5편 |
| 8,000 Hz | 70대 이상 | 부모님을 언급한 답 9편 |
| 10,000 · 12,000 · 14,000 · 16,000 · 18,000 · 20,000 Hz | 60대~20대 이하 | AI 답 24편 전체 |

각 카드에 들어가는 것: 한계·참고 구간·안 들리는 고음 목록 / ① 이 한계를 숫자로 말한 AI 답 편수 · ‘청력검사’ · ‘보조금·지원금(117만 9천~131만 원)’ · ‘만 원’ 가격 편수, 그 상황의 답에서 가장 많이 불린 브랜드 / ② AI 6곳별 검증표(청력검사·보조금·가격·Hz) / ③ 상위 브랜드 GenRank.com 순위·점수·AI 답 24편 언급 편수·브랜드 원문 링크 / ④ 보조금 확인 포인트(국민건강보험공단 15위, 지난주 24위) / ⑤ 상담 때 물어볼 세 가지 / 질문 4개·카테고리 GenRank.com 원문 링크와 측정 주.

## 개별 주소 (라이브)

모두 정적 HTML, 페이지마다 고유한 `<title>`·`<meta name="description">`·`og:image`(1200×630, 200 응답)를 가집니다. sitemap.xml에 57개 주소.

- https://myeot-hz.deed.page/ — 홈
- https://myeot-hz.deed.page/q/health-hearing-best-general/ — 질문 ‘보청기 브랜드 순위 알려줘’ (AI 답 6편 전문)
- https://myeot-hz.deed.page/q/health-hearing-best-general-2/ — 질문 ‘부모님께 해드리기 좋은 보청기 추천해 줘’
- https://myeot-hz.deed.page/q/health-hearing-best-general-3/ · https://myeot-hz.deed.page/q/health-hearing-transactional-general/
- https://myeot-hz.deed.page/brand/phonak/ — Phonak 1위 (40쪽: `/brand/{slug}/`)
- https://myeot-hz.deed.page/brand/nhis/ — 국민건강보험공단 15위
- https://myeot-hz.deed.page/hz/12000/ — 고음 한계 12,000 Hz 결과 + 맞춤 상담 카드 (8쪽: `/hz/{freq}/`)
- https://myeot-hz.deed.page/hz/8000/ · https://myeot-hz.deed.page/hz/4000/
- https://myeot-hz.deed.page/category/ — 순위 40위 + matrix
- https://myeot-hz.deed.page/mobile/ — 390×844 화면 (iframe)
- https://myeot-hz.deed.page/about/ · /privacy/ · /sitemap.xml · /robots.txt

## 반응형 (디자인과 만듦새)

- 스타일은 **`static/style.css` 한 파일**(배포 경로 `/static/style.css`)이며 `dist/`에 복사됩니다. 홈 `<head>`가 `<link rel="stylesheet" href="static/style.css?v=…">`로 불러옵니다.
- 명시적 반응형 규칙: **`@media (max-width: 768px)`**(태블릿 이하 — CTA 1열, 뉴스 박스 1열, 상담 카드 그리드 1열, 빠른 버튼 1열, 표 가로 스크롤) · **`@media (max-width: 480px)`**(휴대전화 — `html{font-size:16px}`, 버튼 최소 높이 52px/60px, 제목·카드 패딩 축소, 브랜드 카드 1열).
- 390×844 실제 Chrome 캡처: 홈·`/mobile/` iframe·`docs/screens/13-mobile-390.png` · `static/mobile-390.png`.

## 쓴 GenRank.com API v2 경로와 쓰임

| 경로 | 쓰는 곳 |
|---|---|
| `GET /api/v2/runs?language=ko&weeks=8` | 최신 완료 측정 주 확인 (2026-12-27) |
| `GET /api/v2/categories/products-health-hearing` | 카테고리 정보(브랜드 193·질문 4) |
| `GET /api/v2/categories/products-health-hearing/rankings?limit=100` | 순위 40위까지 · 지난주 순위 |
| `GET /api/v2/categories/products-health-hearing/history?weeks=10&top=20` | 10주 순위 · 방법론 버전 |
| `GET /api/v2/categories/products-health-hearing/questions?limit=20` | 질문 4개 |
| `GET /api/v2/categories/products-health-hearing/matrix?limit=20` | AI별 언급 수(최근 4주 96번 답) |
| `GET /api/v2/questions/results?slugs=…` | 질문 4개의 답 24편 원문 · 인용 · 개체 |

- 모든 응답은 `data/snapshot.json` · `data/answers.json` 에 그대로 저장하고, 화면은 빌드 때 이 파일만 읽습니다(방문자 브라우저는 GenRank.com API를 호출하지 않습니다).
- 데이터를 보여 주는 곳마다 측정 주(`2026-12-27 주`)를 적고, 질문·브랜드·카테고리 옆에 GenRank.com 원문 링크(질문 `/ko-kr/q/{slug}`, 브랜드 `/ko-kr/e/{slug}`, 카테고리 `/ko-kr/c/products-health-hearing`)를 눈에 보이는 주소 글자로 답니다.
- 순위는 GenRank.com이 AI 6곳의 답변에 이름이 나온 정도로 계산한 값이며 품질·판매량 순위가 아니라고 화면에 적습니다. 출처 표기: `출처: GenRank.com`(이용약관 3조).

## 실행 방법

Node.js 없이 **Python 3.10+** 만 씁니다. 화면에 들어 있는 데이터는 저장된 스냅샷이라 **키 없이도** 빌드됩니다.

```bash
# 1) (선택) 새 측정 주 받기 — 키는 환경변수로만
GENRANK_API_KEY=<발급받은_키> python3 scripts/fetch.py      # data/*.json 갱신 (분당 30건 한도 → 호출 사이 2.2초)

# 2) 정적 사이트 빌드 (dist/ — HTML 57쪽 + og 56장 + sitemap/robots + dist/data/advice.json)
python3 scripts/build.py

# 3) 웹 글꼴 부분집합 (원본 22MB → 0.4MB, woff2)
python3 scripts/subset_fonts.py

# 4) 로컬에서 보기
python3 -m http.server 8080 -d dist   # http://localhost:8080
```

필요한 패키지: `Pillow`(og 그림) · `fonttools` · `brotli`(글꼴 부분집합). `fetch.py`는 표준 라이브러리만 씁니다.

### 주간 갱신

- `scripts/fetch.py`는 `/runs`로 최신 완료 주를 보고, 그 주의 보청기 데이터를 다시 받아 `data/`에 씁니다. `scripts/build.py`가 화면과 `og/`·`sitemap.xml`·`advice.json`을 다시 만듭니다.
- `.github/workflows/refresh.yml`이 매주 일요일 01:00 KST에 같은 순서를 돌리고 `data/`·`dist/`가 바뀌면 커밋합니다. 저장소 Secrets에 `GENRANK_API_KEY`를 넣으면 동작합니다(사람이 `python3 scripts/fetch.py`를 돌린 주에는 자동 작업 없이도 갱신됩니다).
- 새 측정 주: 매주 일요일 00:00 KST 시작. 화면에는 측정 주·이전 측정 주·다음 측정 주를 표시합니다.

## API 키와 안정성

- **키는 환경변수 `GENRANK_API_KEY`에서만** 읽습니다. 저장소·`data/`·`dist/`·화면 어디에도 실제 키 값이 없습니다(저장소 전체에서 키 접두사 패턴 0건). 빌드는 키를 쓰지 않습니다.
- **빈 결과**: `?state=empty` → “이번 주에는 저장된 AI 답이 비어 있습니다…” 안내로 답변 목록을 대체합니다. 검사에서 4,000 Hz마저 ‘안 들려요’인 경우도 “이어폰·볼륨 확인, 이비인후과 청력검사” 안내를 따로 보여 줍니다.
- **느린 응답**: ‘저장된 스냅샷 다시 읽기’가 4초를 넘으면 “4초가 넘습니다… 느린 연결” 안내(`?state=slow`로 체험).
- **API 오류**: 불러오기 실패 시 “새 데이터를 받지 못했습니다. 지금 보이는 숫자는 빌드할 때 저장한 2026-12-27 주 스냅샷입니다. [다시 읽기]”(`?state=error`로 체험).
- **소리를 낼 수 없는 브라우저**: “이 브라우저에서는 소리를 낼 수 없습니다…” 안내.
- **휴대전화**: 320~1440px 반응형 · 390×844 실제 화면 캡처(`/mobile/`, `docs/screens/13-mobile-390.png`) · 버튼 높이 50px 이상 · 넘침 0.
- **개인정보**: 서버 없음, 쿠키·분석 없음, 결과는 `localStorage`의 `myeot-hz:last`·`myeot-hz:history`만. 마이크·카메라·위치 권한 없음.

## 고음 한계 검사: 방법과 한계

- 방법: Web Audio 사인파 8개(4k·8k·10k·12k·14k·16k·18k·20k Hz)를 1.5초씩, 앞뒤 35ms 페이드로 재생. 볼륨은 폰 미디어 볼륨 50% 기준. 처음 안 들리는 고음은 한 번 더 들려주고 확인합니다.
- 참고 구간(성인 645명, 60 dB 중앙값; Rodríguez Valiente 2015, <https://acusticax.com/en/hearing-frequency-by-age/> 정리 표): 20대 이하 18.5 kHz · 20~29세 18 kHz · 30~39세 16.5 kHz · 40~49세 14.5 kHz · 50~59세 12.5 kHz · 60~69세 9.5 kHz · 70~79세 9 kHz 미만. 고음이 나이 들며 먼저 내려간다는 연구: Wang 등 2021 (<https://pmc.ncbi.nlm.nih.gov/articles/PMC8394048/>).
- 한계: 병원 청력검사(주파수별 dB)가 아닙니다. 폰 스피커·이어폰 응답, 볼륨, 주변 소음에 따라 1~2 kHz 달라지고, 블루투스 이어폰(SBC)은 16 kHz 위를 잘라 보내기도 합니다. 12 kHz 위는 1 kHz 오를수록 필요한 음량이 커서 같은 귀도 볼륨에 따라 참고 구간이 달라집니다. 그래서 ‘귀 나이’ 대신 **고음 한계(Hz)** 와 **참고 구간**이라 적고, 화면·상담 카드마다 “진단이 아닙니다”를 표시합니다.

## 저장소 구조

```
scripts/fetch.py          GenRank.com API v2 → data/ (키는 환경변수)
scripts/build.py          data/ → dist/ (HTML 57쪽 · og 56장 · sitemap · robots · advice.json)
scripts/subset_fonts.py   글꼴 부분집합 → dist/static/fonts/*.woff2
scripts/make_video.py     시연 영상(실제 화면 캡처 + PIL 프레임 → ffmpeg)
scripts/deed_upload.py    deed.page manifest 업로드(토큰은 로컬 .config에서만)
data/snapshot.json        카테고리·순위 40·질문 4·10주 기록·matrix
data/answers.json         답 24편 원문·인용·개체
data/discovery.json       발견 숫자(위 표의 모든 값)
static/style.css          스타일 하나 — 반응형 @media (max-width: 768px) · (max-width: 480px)
static/app.js             검사·저장·상담 카드·빠른 버튼·데이터 상태
static/                   favicon.svg · mobile-390.png · demo.mp4 · fonts/
docs/screens/             화면 캡처 13장
dist/                     배포 산출물 (deed.page에 게시) · dist/data/advice.json 포함
.github/workflows/refresh.yml
```

## 만든 도구 · 자료

- **AI 코딩 도구**: Claude Code — 설계 검토, 코드, 문구, 화면 캡처 확인, 시연 영상 프레임.
- **자료**: GenRank.com API v2(출처: GenRank.com) · Rodríguez Valiente(2015) 중앙값 정리 표 · Wang 등(2021) PMC8394048.
- **글꼴**: Gowun Batang, Pretendard (SIL OFL) — 부분집합으로 저장소에 포함.
- 그림·파형·og 그림은 코드(CSS·canvas·PIL)로 만들었고, 외부 이미지·음원은 쓰지 않았습니다(영상의 고음 두 개는 코드로 합성).
