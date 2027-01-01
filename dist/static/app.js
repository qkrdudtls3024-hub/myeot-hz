/* 몇 헤르츠 — app.js
   고음 한계 검사(Web Audio), 결과 저장(localStorage), 부모님께 보내기, 상담 카드 인쇄, .ics, 데이터 상태.
   서버로 아무것도 보내지 않습니다. 마이크·카메라를 쓰지 않습니다. 소리만 냅니다. */
(function () {
  "use strict";
  var FREQS = [4000, 8000, 10000, 12000, 14000, 16000, 18000, 20000];
  var $ = function (id) { return document.getElementById(id); };
  var state = { idx: 0, heard: {}, highest: null, confirm: false, running: false, timer: null };
  var ctx = null, osc = null, gainNode = null, phase = 0, amp = 4, playing = false, raf = null, curFreq = 4000;

  // ---------- 숫자·문구 도우미 ----------
  function comma(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function hzText(n) { return comma(n) + " Hz"; }
  function ageBracket(hz) {
    if (hz >= 20000) return { key: "20s-", label: "20대 이하 참고 구간", age: "20대 이하" };
    if (hz >= 18000) return { key: "20s", label: "20대 참고 구간", age: "20대" };
    if (hz >= 16000) return { key: "30s", label: "30대 참고 구간", age: "30대" };
    if (hz >= 14000) return { key: "40s", label: "40대 참고 구간", age: "40대" };
    if (hz >= 12000) return { key: "50s", label: "50대 참고 구간", age: "50대" };
    if (hz >= 10000) return { key: "60s", label: "60대 참고 구간", age: "60대" };
    if (hz >= 8000) return { key: "70s", label: "70대 이상 참고 구간", age: "70대 이상" };
    return null;
  }

  // ---------- 소리 ----------
  function ensureCtx() {
    if (ctx) return ctx;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try { ctx = new AC(); } catch (e) { ctx = null; }
    return ctx;
  }
  function playTone(freq) {
    curFreq = freq;
    var c = ensureCtx();
    if (!c) { showAlert("이 브라우저에서는 소리를 낼 수 없습니다. 최신 크롬·사파리·엣지에서 열어 주세요."); return; }
    if (c.state === "suspended") { c.resume(); }
    stopTone();
    var t0 = c.currentTime + 0.02;
    osc = c.createOscillator();
    gainNode = c.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, t0);
    gainNode.gain.setValueAtTime(0.0001, t0);
    gainNode.gain.exponentialRampToValueAtTime(0.2, t0 + 0.035);
    gainNode.gain.setValueAtTime(0.2, t0 + 1.35);
    gainNode.gain.exponentialRampToValueAtTime(0.0001, t0 + 1.5);
    osc.connect(gainNode); gainNode.connect(c.destination);
    osc.start(t0); osc.stop(t0 + 1.55);
    playing = true;
    if ($("tone-flag")) $("tone-flag").hidden = false;
    if (state.timer) clearTimeout(state.timer);
    state.timer = setTimeout(function () {
      playing = false;
      if ($("tone-flag")) $("tone-flag").hidden = true;
    }, 1550);
  }
  function stopTone() {
    playing = false;
    if ($("tone-flag")) $("tone-flag").hidden = true;
    if (osc) { try { osc.stop(); } catch (e) {} try { osc.disconnect(); } catch (e) {} osc = null; }
    if (gainNode) { try { gainNode.disconnect(); } catch (e) {} gainNode = null; }
    if (state.timer) { clearTimeout(state.timer); state.timer = null; }
  }

  // ---------- 파형 캔버스 ----------
  function draw() {
    var cv = $("wave");
    if (cv) {
      var dpr = window.devicePixelRatio || 1;
      var w = cv.clientWidth || 320, h = 96;
      if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
        cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      }
      var g = cv.getContext("2d");
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.clearRect(0, 0, w, h);
      // 눈금 점선
      g.strokeStyle = "rgba(22,25,28,.14)"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(0, h / 2 + .5); g.lineTo(w, h / 2 + .5); g.stroke();
      var target = playing ? 30 : 3;
      amp += (target - amp) * 0.12;
      if (playing) phase += 0.16;
      var cycles = Math.max(2, Math.log2(curFreq / 1000) * 5 + 4);
      g.strokeStyle = playing ? "#C0382C" : "#9A9488";
      g.lineWidth = 1.6;
      g.beginPath();
      for (var x = 0; x <= w; x += 1.5) {
        var y = h / 2 + Math.sin((x / w) * Math.PI * 2 * cycles - phase) * amp;
        if (x === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke();
    }
    raf = requestAnimationFrame(draw);
  }

  function fmtDate(iso) { var d = new Date(iso); return d.getFullYear() + "." + (d.getMonth() + 1) + "." + d.getDate(); }

  // ---------- 고음 한계 ↔ GenRank 데이터 결합 상담 카드 ----------
  // 카드 9장(0·4,000·8,000·10,000·12,000·14,000·16,000·18,000·20,000 Hz)은
  // 빌드 때 data/*.json 에서 계산해 HTML(#advice-live)에 정적으로 들어 있다.
  // 여기서는 한계에 맞는 카드 한 장을 골라 보여 주거나 결과 아래로 복제한다.
  var BAND_KEYS = [0, 4000, 8000, 10000, 12000, 14000, 16000, 18000, 20000];
  function bandKey(hz) {
    if (hz == null) return 8000;
    if (hz <= 0) return 0;
    var k = 8000;
    for (var i = 0; i < BAND_KEYS.length; i++) { if (BAND_KEYS[i] <= hz) k = BAND_KEYS[i]; }
    return k;
  }
  function adviceSource(key) {
    return document.querySelector('#advice-live .advice[data-band="' + key + '"]');
  }
  function renderAdvice(hz) {
    var box = $("res-advice");
    if (!box) return;
    var src = adviceSource(bandKey(hz));
    if (!src) { box.innerHTML = ""; return; }
    var c = src.cloneNode(true);
    c.hidden = false;
    box.innerHTML = "";
    box.appendChild(c);
  }
  function setQuick(band) {
    var btns = document.querySelectorAll(".quick-btn");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("aria-pressed", btns[i].getAttribute("data-band") === band ? "true" : "false");
    }
    var cards = document.querySelectorAll("#advice-live .advice");
    for (var j = 0; j < cards.length; j++) {
      cards[j].hidden = cards[j].getAttribute("data-band") !== band;
    }
    var hint = $("quick-hint");
    if (hint) hint.hidden = true;
  }

  // ---------- 검사 기록(여러 번 재어 비교) ----------
  function history() {
    try { var h = JSON.parse(localStorage.getItem("myeot-hz:history") || "[]"); return Array.isArray(h) ? h : []; } catch (e) { return []; }
  }
  function pushHistory(hz) {
    var h = history();
    h.push({ hz: hz, at: new Date().toISOString() });
    if (h.length > 12) h = h.slice(-12);
    try { localStorage.setItem("myeot-hz:history", JSON.stringify(h)); } catch (e) {}
  }
  function diffText(prev, hz) {
    if (prev.hz === hz) return "같은 " + hzText(hz);
    var d = hz - prev.hz;
    return (d > 0 ? "+" : "−") + comma(Math.abs(d)) + " Hz " + (d > 0 ? "올라감" : "내려감");
  }

  // ---------- 검사 흐름 ----------
  function show(id) {
    ["t-idle", "t-run", "t-result"].forEach(function (k) {
      var el = $(k); if (el) el.hidden = (k !== id);
    });
  }
  function showAlert(msg) {
    var el = $("t-alert");
    if (!el) return;
    if (msg) { el.textContent = msg; el.hidden = false; } else { el.hidden = true; }
  }
  function ask(i) {
    state.idx = i; state.confirm = false;
    var f = FREQS[i];
    show("t-run"); showAlert("");
    if ($("hz-now")) $("hz-now").innerHTML = comma(f) + "<small>Hz</small>";
    if ($("test-progress")) $("test-progress").textContent = FREQS.length + "개 중 " + (i + 1) + "번째 고음";
    if ($("test-q")) $("test-q").textContent = "삐 소리가 들렸나요?";
    if ($("btn-heard")) $("btn-heard").disabled = false;
    if ($("btn-missed")) $("btn-missed").disabled = false;
    playTone(f);
  }
  function startTest() {
    var c = ensureCtx();
    if (!c) { showAlert("이 브라우저에서는 소리를 낼 수 없습니다. 최신 크롬·사파리·엣지에서 열어 주세요."); return; }
    state = { idx: 0, heard: {}, highest: null, confirm: false, running: true, timer: null };
    if (window.AudioContext && c.state === "suspended") c.resume();
    ask(0);
  }
  function onHeard() {
    if (!state.running) return;
    state.heard[state.idx] = true;
    if (state.idx >= FREQS.length - 1) { finish(FREQS[FREQS.length - 1]); return; }
    ask(state.idx + 1);
  }
  function onMissed() {
    if (!state.running) return;
    if (!state.confirm) {
      state.confirm = true;
      if ($("test-q")) $("test-q").textContent = "한 번 더 들려드릴게요. 이번에도 안 들리면 ‘안 들려요’를 누르세요.";
      playTone(FREQS[state.idx]);
      return;
    }
    state.heard[state.idx] = false;
    finish(state.idx > 0 ? FREQS[state.idx - 1] : 0);
  }
  function stopTest() {
    state.running = false; stopTone(); show("t-idle"); showAlert("");
  }
  function finish(highest) {
    state.running = false; state.highest = highest; stopTone();
    show("t-result");
    renderResult(highest, true);
  }
  function renderResult(hz, save) {
    var b = ageBracket(hz);
    if ($("res-hz")) $("res-hz").innerHTML = hz ? comma(hz) + "<small>Hz</small>" : "4,000<small>Hz 미만</small>";
    if ($("res-bracket")) {
      if (b) $("res-bracket").innerHTML = "고음 한계 <b>" + hzText(hz) + "</b> · " + b.label;
      else $("res-bracket").innerHTML = "4,000 Hz도 안 들렸습니다. 이어폰·볼륨을 확인하고 다시 재 보세요.";
    }
    if ($("res-note")) {
      $("res-note").textContent = b
        ? "참고 구간은 성인 645명 연구(Rodríguez Valiente, 2015)의 60 dB 중앙값을 옮긴 어림값입니다. 기기·볼륨·주변 소음에 따라 1~2 kHz 달라지며, 의학적 진단이 아닙니다."
        : "귀가 안 좋다는 뜻이 아닐 수 있습니다. 이어폰이 제대로 꽂혔는지, 볼륨이 0이 아닌지 먼저 확인하세요. 계속 안 들리면 이비인후과에서 청력검사를 받아 보세요.";
    }
    // 주파수 표
    var tb = $("res-table");
    if (tb) {
      var html = "";
      for (var i = 0; i < FREQS.length; i++) {
        var f = FREQS[i], mark;
        if (state.heard[i] === true) mark = '<span class="freq-heard">들림</span>';
        else if (state.heard[i] === false) mark = '<span class="freq-missed">안 들림</span>';
        else mark = '<span class="flat">—</span>';
        html += "<tr><td>" + comma(f) + " Hz</td><td>" + mark + "</td></tr>";
      }
      tb.innerHTML = html;
    }
    // 비교 배너 (보내온 사람)
    var from = fromHz();
    if (from && $("res-compare")) {
      $("res-compare").hidden = false;
      $("res-compare").innerHTML = "보내온 사람의 한계는 <b>" + hzText(from) + "</b>, 내 한계는 <b>" + hzText(hz) + "</b>입니다.";
    }
    // 인쇄 카드 채우기
    fillCounsel(hz, b);
    // 이 한계에 맞는 상담 카드 & AI 답변 검증 (GenRank.com 데이터 결합)
    renderAdvice(hz);
    if (save) {
      var prev = stored();
      var histEl = $("res-history");
      if (prev && typeof prev.hz === "number" && histEl) {
        histEl.hidden = false;
        histEl.innerHTML = "지난 검사 " + hzText(prev.hz) + " (" + fmtDate(prev.at) + ") → 이번 " + hzText(hz) + " · " + diffText(prev, hz) + " · 저장된 검사 " + (history().length + 1) + "회";
      }
      pushHistory(hz);
      try { localStorage.setItem("myeot-hz:last", JSON.stringify({ hz: hz, at: new Date().toISOString() })); } catch (e) {}
      var url = hz ? (location.origin + "/hz/" + hz + "/") : null;
      if ($("btn-hz-page")) {
        if (url) { $("btn-hz-page").href = url; $("btn-hz-page").hidden = false; } else { $("btn-hz-page").hidden = true; }
      }
    }
  }

  // ---------- 저장된 결과 ----------
  function stored() { try { return JSON.parse(localStorage.getItem("myeot-hz:last") || "null"); } catch (e) { return null; } }
  function fromHz() {
    var p = new URLSearchParams(location.search).get("from");
    var n = parseInt(p, 10);
    return (n && n >= 4000 && n <= 20000) ? n : null;
  }
  function showStored() {
    var s = stored(), el = $("saved-banner");
    if (!s || !el) return;
    if (new URLSearchParams(location.search).get("nosave") === "1") return;
    var ds = fmtDate(s.at);
    var h = history(), prev = null;
    for (var i = h.length - 2; i >= 0; i--) {
      if (h[i] && typeof h[i].hz === "number" && h[i].hz !== s.hz) { prev = h[i]; break; }
    }
    var extra = prev ? " · 그전 " + hzText(prev.hz) + " 대비 " + diffText(prev, s.hz) : "";
    var cnt = h.length ? " · 저장된 검사 " + h.length + "회" : "";
    el.hidden = false;
    el.innerHTML = "지난번 검사: <b>" + hzText(s.hz) + "</b> (" + ds + ")" + extra + cnt + " · <a href=\"#test\">다시 재기</a> · <a href=\"#return\">다시 찾아올 이유</a>";
  }
  function showFrom() {
    var from = fromHz(), el = $("from-banner");
    if (!from || !el) return;
    el.hidden = false;
    el.innerHTML = "보내온 검사 — 보낸 분의 고음 한계는 <b>" + hzText(from) + "</b>입니다. 같은 자리에서 내 한계도 재 보세요. 내 검사가 끝나면 두 한계를 나란히 보여 드립니다.";
  }

  // ---------- 보내기·복사·인쇄·달력 ----------
  function shareText(hz) {
    return "고음 한계 " + hzText(hz) + " — 폰으로 60초 만에 재 봤어요. 당신도 한번: " + location.origin + "/?from=" + hz + "#test";
  }
  function copyText(t) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(t).then(function () { return true; }, function () { return legacyCopy(t); });
    }
    return Promise.resolve(legacyCopy(t));
  }
  function legacyCopy(t) {
    try {
      var ta = document.createElement("textarea"); ta.value = t; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); var ok = document.execCommand("copy"); document.body.removeChild(ta); return ok;
    } catch (e) { return false; }
  }
  function msg(t) { var el = $("share-msg"); if (el) { el.textContent = t; el.hidden = false; } }

  function currentHz() {
    if (state.highest != null) return state.highest;
    var s = stored();
    return s && s.hz ? s.hz : null;
  }
  function shareParent() {
    var hz = currentHz() || 12000;
    var text = shareText(hz);
    if (navigator.share) {
      navigator.share({ title: "몇 헤르츠 — 고음 한계 검사", text: text, url: location.origin + "/?from=" + hz + "#test" })
        .then(function () { msg("보냈습니다."); }, function () {});
      return;
    }
    copyText(text).then(function (ok) { msg(ok ? "링크를 복사했습니다 — 카카오톡에 붙여 넣어 보내세요." : "링크: " + location.origin + "/?from=" + hz + "#test"); });
  }
  function copyResult() {
    var hz = currentHz();
    if (!hz) return;
    var b = ageBracket(hz);
    var t = "나는 " + hzText(hz) + "까지 들렸다" + (b ? " (" + b.label + ")" : "") + " — 몇 헤르츠 · GenRank.com 보청기 편 " + location.origin + "/hz/" + hz + "/";
    copyText(t).then(function (ok) { msg(ok ? "결과 문장을 복사했습니다." : t); });
  }
  function fillCounsel(hz, b) {
    var use = (hz != null) ? hz : currentHz();
    if ($("c-hz")) $("c-hz").textContent = use ? hzText(use) : "—";
    if ($("c-age")) $("c-age").textContent = use ? (ageBracket(use) ? ageBracket(use).label : "4,000 Hz 미만") : "—";
    if ($("c-date")) { var d = new Date(); $("c-date").textContent = d.getFullYear() + ". " + (d.getMonth() + 1) + ". " + d.getDate() + "."; }
    var rows = ["4,000 Hz (말소리 고음)", "8,000 Hz", "10,000 Hz", "12,000 Hz", "14,000 Hz", "16,000 Hz", "18,000 Hz", "20,000 Hz"];
    var ck = $("c-freqs");
    if (ck && use) {
      var html = "";
      for (var i = 0; i < FREQS.length; i++) {
        if (FREQS[i] > use) html += "<li>" + rows[i] + " — 안 들림</li>";
        else html += "<li>" + rows[i] + " — 들림</li>";
      }
      ck.innerHTML = html;
    }
  }
  function printCard() {
    fillCounsel(state.highest != null ? state.highest : null);
    document.body.classList.add("printing");
    window.print();
    setTimeout(function () { document.body.classList.remove("printing"); }, 800);
  }
  window.addEventListener("afterprint", function () { document.body.classList.remove("printing"); });

  function downloadIcs() {
    var hz = currentHz();
    var d = new Date(); d.setDate(d.getDate() + 90); d.setHours(20, 0, 0, 0);
    function pad(n) { return (n < 10 ? "0" : "") + n; }
    var dt = "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + "T" + pad(d.getHours()) + pad(d.getMinutes()) + "00";
    var uid = "myeot-hz-" + Date.now() + "@myeot-hz.deed.page";
    var ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//myeot-hz//ko", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
      "UID:" + uid, "DTSTAMP:" + dt, "DTSTART:" + dt, "DTEND:" + dt.replace("T200000", "T203000"),
      "SUMMARY:고음 한계 다시 재기 (몇 헤르츠)", "DESCRIPTION:3개월 전 고음 한계 " + (hz ? hzText(hz) : "-") + ". 이어폰 끼고 같은 자리에서 다시 재 보세요. " + location.origin + "/",
      "URL:" + location.origin + "/", "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:고음 한계 다시 재기", "TRIGGER:-PT15M", "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    var blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "myeot-hz-3months.ics";
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    msg("3개월 뒤(〈" + d.getFullYear() + "." + (d.getMonth() + 1) + "." + d.getDate() + "〉) 저녁 8시 알림 파일을 받았습니다. 휴대폰 달력에서 여세요.");
  }

  // ---------- 데이터 상태 (저장된 스냅샷 다시 읽기) ----------
  // 상태 문구는 여기 한 곳에만 둔다. 맨 위 띠(#state-banner)와 아래 상태 줄(#data-status)에 같이 뜬다.
  var STATE_TEXT = {
    error: "API 오류 — 새 데이터를 받지 못했습니다. 지금 보이는 숫자는 빌드할 때 저장한 2026-12-27 주 스냅샷입니다. [다시 읽기]",
    slow: "느린 응답 — 저장된 스냅샷 다시 읽기가 4초를 넘었습니다. 연결이 느린 것 같습니다. 잠시만 더 기다려 주세요…",
    empty: "빈 결과 — 이번 주에는 저장된 AI 답이 비어 있습니다. 질문 목록과 순위는 지난주 스냅샷을 보고 있습니다."
  };
  function setStatus(cls, text) {
    var box = $("data-status");
    if (!box) return;
    box.className = "status-box " + (cls || "");
    var t = $("data-status-text"); if (t) t.textContent = text;
  }
  function setBanner(kind, text) {
    var b = $("state-banner");
    if (!b) return;
    if (!text) { b.hidden = true; b.textContent = ""; return; }
    b.className = "state-banner " + (kind || "");
    b.textContent = text;
    b.hidden = false;
  }
  function loadData(force) {
    var box = $("data-status");
    if (!box) return;
    var params = new URLSearchParams(location.search);
    var mode = params.get("state");
    var ctrl = (window.AbortController) ? new AbortController() : null;
    var timedOut = false;
    setStatus("", "불러오는 중… 저장된 스냅샷을 다시 읽고 있습니다.");
    setBanner("", "");
    var slowTimer = setTimeout(function () { timedOut = true; setStatus("slow", STATE_TEXT.slow); setBanner("slow", STATE_TEXT.slow); }, 4000);
    var p;
    if (mode === "error") {
      p = new Promise(function (_, rej) { setTimeout(function () { rej(new Error("demo-error")); }, 400); });
    } else if (mode === "slow") {
      p = new Promise(function (res) { setTimeout(res, 9000); }).then(function () { return fetch("data/discovery.json", { cache: "no-store" }); });
    } else {
      p = fetch("data/discovery.json" + (force ? "?t=" + Date.now() : ""), { cache: "no-store", signal: ctrl ? ctrl.signal : undefined });
    }
    p.then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.json();
    }).then(function (d) {
      clearTimeout(slowTimer);
      if (mode === "empty" || !d || d.answers_ok === 0) {
        setStatus("err", STATE_TEXT.empty);
        setBanner("err", STATE_TEXT.empty);
        return;
      }
      setBanner("", "");
      setStatus("", "저장된 스냅샷을 읽었습니다 — 측정 주 " + d.week_start + " · 답 " + d.answers_ok + "편 · 청력검사 " + d.hearing_test_answers + "편 · Hz " + d.hz_answers + "편. 지금 보이는 숫자가 이 스냅샷과 같습니다.");
    }).catch(function () {
      clearTimeout(slowTimer);
      setStatus("err", STATE_TEXT.error);
      setBanner("err", STATE_TEXT.error);
    });
  }

  // ---------- 시작 ----------
  function init() {
    if (!$("test")) return;
    showStored(); showFrom();
    if ($("btn-start")) $("btn-start").addEventListener("click", startTest);
    if ($("btn-heard")) $("btn-heard").addEventListener("click", onHeard);
    if ($("btn-missed")) $("btn-missed").addEventListener("click", onMissed);
    if ($("btn-stop")) $("btn-stop").addEventListener("click", stopTest);
    if ($("btn-again")) $("btn-again").addEventListener("click", startTest);
    if ($("btn-share")) $("btn-share").addEventListener("click", shareParent);
    if ($("btn-copy-result")) $("btn-copy-result").addEventListener("click", copyResult);
    if ($("btn-print")) $("btn-print").addEventListener("click", printCard);
    if ($("btn-ics")) $("btn-ics").addEventListener("click", downloadIcs);
    if ($("btn-reload-data")) $("btn-reload-data").addEventListener("click", function () { loadData(true); });
    // 빠른 상황 버튼 — 소리 없이 그 한계의 상담 카드로 바로
    var qbtns = document.querySelectorAll(".quick-btn");
    for (var qi = 0; qi < qbtns.length; qi++) {
      qbtns[qi].addEventListener("click", function () { setQuick(this.getAttribute("data-band")); });
    }
    // ?state=empty 이면 답변 영역에 빈 결과 안내
    if (new URLSearchParams(location.search).get("state") === "empty") {
      var el = $("answers-empty");
      if (el) el.hidden = false;
      var list = $("answers-list");
      if (list) list.hidden = true;
    }
    // 저장된 결과가 있으면 결과 칸을 바로 채워 둔다 (검사는 다시 누르면 시작)
    var s = stored();
    if (s && s.hz) {
      state.heard = {};
      renderResult(s.hz, false);
      if ($("t-result")) $("t-result").hidden = true;
    }
    draw();
    loadData(false);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
