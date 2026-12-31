#!/usr/bin/env python3
"""몇 헤르츠 — GenRank.com API v2 스냅샷 수집 스크립트.

- API 키는 환경변수 GENRANK_API_KEY 에서만 읽는다. 저장소·화면 어디에도 쓰지 않는다.
- 한국 지수(language=ko)의 '보청기'(products-health-hearing) 순위·질문·답변·주간 기록을
  data/snapshot.json, data/answers.json, data/discovery.json 에 저장한다.
  (GenRank.com 이용약관 3조: 받은 데이터 보관 허용, 출처 표기 "출처: GenRank.com")
- 발견 숫자(몇 편이 '청력검사'를 말했나, 몇 편이 Hz를 말했나 …)는 모두 이 스크립트가
  받은 응답 원문에서 정규식으로 센 값이다. 손으로 적은 숫자는 없다.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
BASE = "https://www.genrank.com/api/v2"
LANGUAGE = "ko"
CATEGORY = "products-health-hearing"
TOP_N = 40
HISTORY_WEEKS = 10
HISTORY_TOP = 20

# 답변 원문에서 세는 규칙 (모두 discovery.json에 편수와 횟수를 함께 남긴다)
PATTERNS = {
    "hearing_test": r"청력\s*검사|청각\s*검사",
    "hz": r"Hz|헤르츠|kHz|킬로헤르츠",
    "db": r"dB|데시벨",
    "subsidy": r"보조금|지원금|급여",
    "amount_117_131": r"117\s*만|131\s*만",
    "price_manwon": r"\d+\s*만\s*원",
    "fitting": r"피팅|조절",
    "trial": r"시험\s*착용|체험|청음",
    "battery": r"충전식|배터리",
    "brand_phonak": r"포낙|Phonak|phonak",
    "brand_oticon": r"오티콘|Oticon|oticon",
    "brand_signia": r"시그니아|Signia|signia",
    "brand_starkey": r"스타키|Starkey|starkey",
    "brand_widex": r"와이덱스|Widex|widex",
    "brand_beltone": r"벨톤|Beltone|beltone",
    "brand_resound": r"리사운드|ReSound|resound",
    "brand_pisenet": r"피스넷",
    "tv": r"\bTV\b|티비",
    "parent": r"부모님",
}


def get_json(url, headers=None, tries=3):
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8")), dict(r.headers)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 + attempt * 4)
    raise RuntimeError(f"request failed: {url}: {last}")


def genrank(path_q):
    """GenRank API 한 번 호출 (분당 30건 한도 → 호출 사이 2.2초)."""
    url = f"{BASE}/{path_q}"
    if "language=" not in url:
        url += ("&" if "?" in url else "?") + "language=" + LANGUAGE
    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        sys.exit("GENRANK_API_KEY 환경변수가 없습니다.")
    data, headers = get_json(url, {"Authorization": "Bearer " + key, "Accept": "application/json"})
    time.sleep(2.2)
    return data, headers


def count(text, pattern):
    return len(re.findall(pattern, text))


def main():
    snapshot = {"fetched_at": datetime.now(KST).isoformat(timespec="seconds")}

    # 1) 최신 완료 주 확인
    runs, hdr = genrank("/runs?language=ko&weeks=8")
    latest = None
    for run in runs.get("runs", []):
        if run.get("scope") == "national" and run.get("language") == LANGUAGE and run.get("status") == "completed":
            if latest is None or run.get("week_start", "") > latest.get("week_start", ""):
                latest = run
    snapshot["latest_run"] = latest
    snapshot["week_start"] = latest["week_start"] if latest else None

    # 2) 카테고리 · 순위 · 질문 · 주간 기록 · 매트릭스
    cat, _ = genrank(f"/categories/{CATEGORY}")
    snapshot["category"] = cat.get("category")
    snapshot["ancestors"] = cat.get("ancestors", [])
    snapshot["rollup"] = cat.get("rollup", {})

    rankings, _ = genrank(f"/categories/{CATEGORY}/rankings?limit=100")
    snapshot["week_start"] = rankings.get("week_start") or snapshot["week_start"]
    snapshot["previous_week"] = rankings.get("previous_week")
    snapshot["methodology_version"] = rankings.get("methodology_version")
    snapshot["rankings"] = rankings.get("rankings", [])[:TOP_N]
    snapshot["rankings_total"] = rankings.get("total")

    questions, _ = genrank(f"/categories/{CATEGORY}/questions?limit=20")
    snapshot["questions"] = questions.get("questions", [])

    history, _ = genrank(f"/categories/{CATEGORY}/history?weeks={HISTORY_WEEKS}&top={HISTORY_TOP}")
    snapshot["history"] = {
        "weeks": [w.get("week_start") for w in history.get("weeks", [])],
        "entities": history.get("entities", []),
        "points": history.get("points", []),
        "methodology": [w.get("methodology_version") for w in history.get("weeks", [])],
    }

    matrix, _ = genrank(f"/categories/{CATEGORY}/matrix?limit=20")
    snapshot["matrix"] = {
        "window": matrix.get("window"),
        "surfaces": matrix.get("surfaces", []),
        "rows": matrix.get("rows", []),
    }
    snapshot["models"] = [{"model_id": s.get("model_id"), "name": s.get("name"), "weight": s.get("weight")}
                          for s in matrix.get("surfaces", [])]

    # 3) 질문 4개의 답변 원문 (질문 하나 = 1건)
    slugs = [q["slug"] for q in snapshot["questions"]]
    bulk, _ = genrank("/questions/results?slugs=" + ",".join(urllib.parse.quote(s) for s in slugs))
    results = bulk.get("results", [])
    model_names = {}
    for r in results:
        for m in r.get("models", []):
            model_names[m["model_id"]] = m.get("name")

    answers = []
    for r in results:
        q = r.get("question", {})
        for resp in r.get("responses", []):
            text = resp.get("response_text") or ""
            answers.append({
                "question_slug": q.get("slug"),
                "question_text": q.get("text"),
                "week_start": r.get("week_start"),
                "model_id": resp.get("model_id"),
                "model_name": model_names.get(resp.get("model_id"), resp.get("model_id")),
                "status": resp.get("status"),
                "measured_at": resp.get("measured_at"),
                "response_text": text,
                "entities": resp.get("entities", []),
                "citations": resp.get("citations", []),
            })

    # 4) 발견 숫자 — 답변 원문에서 센다
    ok = [a for a in answers if a["status"] == "ok"]
    disc = {"questions": len(results), "answers_total": len(answers), "answers_ok": len(ok)}
    for key, pat in PATTERNS.items():
        disc[f"{key}_answers"] = sum(1 for a in ok if re.search(pat, a["response_text"]))
        disc[f"{key}_times"] = sum(count(a["response_text"], pat) for a in ok)
    disc["test_answers_without_hz"] = sum(
        1 for a in ok
        if re.search(PATTERNS["hearing_test"], a["response_text"]) and not re.search(PATTERNS["hz"], a["response_text"]))
    disc["test_answers_without_number"] = sum(
        1 for a in ok
        if re.search(PATTERNS["hearing_test"], a["response_text"])
        and not re.search(r"\d+\s*(?:Hz|kHz|kHz|dB|데시벨)", a["response_text"]))
    # AI별: 4편 중 몇 편이 '청력검사'를 말했나
    per_model = {}
    for a in ok:
        m = a["model_name"]
        d = per_model.setdefault(m, {"answers": 0, "hearing_test": 0, "hz": 0})
        d["answers"] += 1
        if re.search(PATTERNS["hearing_test"], a["response_text"]):
            d["hearing_test"] += 1
        if re.search(PATTERNS["hz"], a["response_text"]):
            d["hz"] += 1
    disc["per_model"] = per_model
    # 질문별
    per_q = {}
    for a in ok:
        d = per_q.setdefault(a["question_slug"], {"answers": 0, "hearing_test": 0})
        d["answers"] += 1
        if re.search(PATTERNS["hearing_test"], a["response_text"]):
            d["hearing_test"] += 1
    disc["per_question"] = per_q

    # 주간 순위에서 읽은 사실
    ranks = snapshot["rankings"]
    disc["top4_same_10weeks"] = None
    weeks = snapshot["history"]["weeks"]
    if len(weeks) >= 2:
        by_ent = {}
        for p in snapshot["history"]["points"]:
            by_ent.setdefault(p["entity_id"], {})[p["week_start"]] = p.get("rank")
        top4_ids = [e["id"] for e in snapshot["history"]["entities"] if e.get("current_rank") in (1, 2, 3, 4)]
        stable = [eid for eid in top4_ids
                  if all(by_ent.get(eid, {}).get(w) == by_ent.get(eid, {}).get(weeks[0]) for w in weeks)]
        disc["top4_same_10weeks"] = len(stable) == 4 and len(top4_ids) == 4
    disc["week_start"] = snapshot["week_start"]
    disc["previous_week"] = snapshot["previous_week"]
    disc["methodology_version"] = snapshot["methodology_version"]
    disc["brands_total"] = snapshot["category"].get("brands") if snapshot.get("category") else None
    disc["ranking_1"] = ranks[0] if ranks else None
    disc["ranking_top10"] = [(r["rank"], r["name"], r.get("previous_rank")) for r in ranks[:10]]

    # 5) 저장
    os.makedirs("data", exist_ok=True)
    with open("data/snapshot.json", "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=1)
    with open("data/answers.json", "w", encoding="utf-8") as f:
        json.dump({"week_start": snapshot["week_start"], "answers": answers}, f, ensure_ascii=False, indent=1)
    with open("data/discovery.json", "w", encoding="utf-8") as f:
        json.dump(disc, f, ensure_ascii=False, indent=1)

    print("week:", snapshot["week_start"], "| methodology:", snapshot["methodology_version"],
          "| rankings:", len(snapshot["rankings"]), "/", snapshot["rankings_total"],
          "| questions:", len(results), "| answers:", len(ok))
    print("hearing_test: answers", disc["hearing_test_answers"], "times", disc["hearing_test_times"])
    print("hz: answers", disc["hz_answers"], "| db:", disc["db_answers"],
          "| test_without_hz:", disc["test_answers_without_hz"])
    print("subsidy:", disc["subsidy_answers"], "| 117/131:", disc["amount_117_131_answers"],
          "| price:", disc["price_manwon_answers"])
    print("per_model:", json.dumps(disc["per_model"], ensure_ascii=False))
    print("top10:", disc["ranking_top10"])
    print("quota:", {k: v for k, v in hdr.items() if "quota" in k.lower() or "ratelimit" in k.lower()})


if __name__ == "__main__":
    main()
