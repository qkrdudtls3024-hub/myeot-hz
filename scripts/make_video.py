#!/usr/bin/env python3
"""몇 헤르츠 시연 영상 — 실제 화면 캡처 PNG + PIL 프레임 합성 → ffmpeg MP4 (1280x720, 24fps, H.264).
소리: 검사 장면의 4,000/8,000 Hz 사인파(작게)만 직접 합성한다(외부 음원 없음)."""
import math
import os
import struct
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
SHOT_H = 630          # 화면 캡처가 차지하는 높이(아래 90px는 자막 띠)
BROWSER = "/workspace/browser"
ROOT = "/workspace/12-31-genrank-v2"
OUT = os.path.join(ROOT, "demo_video.mp4")
AUDIO = os.path.join(ROOT, "_demo_audio.wav")

PAPER = (243, 239, 230)
INK = (22, 25, 28)
SOFT = (71, 77, 84)
FAINT = (120, 125, 131)
LINE = (214, 207, 189)
RED = (192, 56, 44)
BLUE = (30, 78, 121)

F_SERIF_B = os.path.join(ROOT, "repo/static/fonts/GowunBatang-Bold.ttf")
F_SANS_XB = os.path.join(ROOT, "repo/static/fonts/Pretendard-ExtraBold.otf")
F_SANS_B = os.path.join(ROOT, "repo/static/fonts/Pretendard-Bold.otf")
F_SANS_R = os.path.join(ROOT, "repo/static/fonts/Pretendard-Regular.otf")

f_brand_big = ImageFont.truetype(F_SERIF_B, 150)
f_serif_l = ImageFont.truetype(F_SERIF_B, 62)
f_serif_m = ImageFont.truetype(F_SERIF_B, 44)
f_sans_m = ImageFont.truetype(F_SANS_B, 30)
f_sans_s = ImageFont.truetype(F_SANS_R, 22)
f_sans_xs = ImageFont.truetype(F_SANS_R, 17)
f_sub = ImageFont.truetype(F_SANS_B, 25)

_meas = ImageDraw.Draw(Image.new("RGB", (10, 10)))


def wrap(text, font, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if _meas.textlength(cur + ch, font=font) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def draw_sub(d, text, y0=640, color=(246, 242, 232)):
    lines = wrap(text, f_sub, W - 80)[:2]
    y = y0 if len(lines) == 1 else y0 - 15
    for ln in lines:
        d.text((40, y), ln, font=f_sub, fill=color)
        y += 33


def base_shot(path):
    im = Image.open(path).convert("RGB")
    return im


def frame_for(scene, t):
    dur = scene["dur"]
    p = max(0.0, min(1.0, t / dur))
    canvas = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(canvas)
    if scene["kind"] == "shot":
        src = scene["img"]
        w0, h0 = src.size
        z = 1.0 + scene.get("zto", 0.035) * p
        cw, ch = int(w0 / z), int(h0 / z)
        ox = int((w0 - cw) * 0.5); oy = int((h0 - ch) * 0.25)
        crop = src.crop((ox, oy, ox + cw, oy + ch)).resize((W, SHOT_H), Image.LANCZOS)
        canvas.paste(crop, (0, 0))
    elif scene["kind"] == "strip":
        # 화면 일부 띠를 종이 위에 크게 놓는다
        strip = scene["img"]
        sw, sh = strip.size
        tw = 1160
        th = int(sh * tw / sw)
        s = strip.resize((tw, th), Image.LANCZOS)
        ft = ImageFont.truetype(F_SERIF_B, 36)
        for i, ln in enumerate(wrap(scene["title"], ft, W - 120)[:2]):
            d.text((60, 42 + i * 46), ln, font=ft, fill=INK)
        d.line([(60, 138), (W - 60, 138)], fill=INK, width=2)
        canvas.paste(s, ((W - tw) // 2, 162))
        d.text((60, 162 + th + 24), scene.get("note", ""), font=f_sans_s, fill=FAINT)
    elif scene["kind"] == "mobile":
        m = scene["img"]  # 800x846
        m2 = m.resize((int(800 * 0.70), int(846 * 0.70)), Image.LANCZOS)
        x = (W - m2.size[0]) // 2
        canvas.paste(m2, (x, 20))
        d.text((W - 60 - _meas.textlength("390 × 844", font=f_sans_m), 40), "390 × 844", font=f_sans_m, fill=FAINT)
    elif scene["kind"] == "card":
        d.rectangle([0, 0, 10, H], fill=RED)
        d.line([(70, 86), (W - 70, 86)], fill=INK, width=2)
        d.line([(70, 600), (W - 70, 600)], fill=LINE, width=2)
        if scene.get("big"):
            d.text((66, 128), scene["big"], font=f_brand_big, fill=INK)
            y = 330
        else:
            d.text((70, 104), "몇 헤르츠", font=f_serif_l, fill=INK)
            d.text((330, 132), "GenRank.com 보청기 편", font=f_sans_s, fill=FAINT)
            d.text((70, 196), scene["title"], font=f_serif_m, fill=INK)
            y = 282
        for i, ln in enumerate(scene["lines"]):
            fnt = f_sans_m if i == 0 else f_sans_s
            d.text((70, y), ln, font=fnt, fill=SOFT if i == 0 else FAINT)
            y += 50 if i == 0 else 36
    # 하단 자막 띠
    d.rectangle([0, SHOT_H, W, H], fill=INK)
    for (t0, t1, text) in scene.get("subs", []):
        if t0 <= t < t1:
            draw_sub(d, text)
    # 출처 줄
    d.text((40, H - 24), "몇 헤르츠 · myeot-hz.deed.page · 출처: GenRank.com · 2026-12-27 측정 주", font=f_sans_xs, fill=(160, 160, 150))
    if scene.get("label"):
        tw = _meas.textlength(scene["label"], font=f_sans_xs)
        d.text((W - 40 - tw, H - 24), scene["label"], font=f_sans_xs, fill=(190, 186, 170))
    # 첫 6프레임은 종이색에서 부드럽게 나타난다
    if t < 0.25 and scene["kind"] != "card":
        k = t / 0.25
        canvas = Image.blend(Image.new("RGB", (W, H), PAPER), canvas, k)
    return canvas


def make_audio(duration, cues):
    """검사 장면의 단음 cue[(t_start, freq, dur)] 를 담은 조용한 WAV."""
    sr = 44100
    buf = np.zeros(int(sr * duration), dtype=np.float32)
    for (t0, freq, dd) in cues:
        n0 = int(sr * t0); n = int(sr * dd)
        if n0 + n >= len(buf):
            n = len(buf) - n0 - 1
        if n <= 0:
            continue
        tt = np.arange(n) / sr
        env = np.minimum(1.0, tt / 0.03) * np.minimum(1.0, (dd - tt) / 0.08)
        wave_ = 0.09 * np.sin(2 * np.pi * freq * tt) * np.clip(env, 0, 1)
        buf[n0:n0 + n] += wave_.astype(np.float32)
    pcm = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open(AUDIO, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes(pcm.tobytes())


def main():
    shots = {
        "home": os.path.join(BROWSER, "v3-01-home-top-2026-12-31-220318.png"),
        "quick": os.path.join(BROWSER, "v3-02-quick-advice-2026-12-31-220329.png"),
        "run": os.path.join(BROWSER, "v3-03-test-12000hz-2026-12-31-220418.png"),
        "result": os.path.join(BROWSER, "v3-04-result-advice-2026-12-31-220445.png"),
        "actions": os.path.join(BROWSER, "v3-05-result-actions-2026-12-31-220453.png"),
        "findings": os.path.join(BROWSER, "v3-06-findings-2026-12-31-220502.png"),
        "ranking": os.path.join(BROWSER, "v3-07-ranking-v9-2026-12-31-220616.png"),
        "category": os.path.join(BROWSER, "v3-08-category-2026-12-31-220642.png"),
        "question": os.path.join(BROWSER, "v3-09-question-2026-12-31-220654.png"),
        "hz": os.path.join(BROWSER, "v3-10-hz12000-v9-2026-12-31-220630.png"),
        "from": os.path.join(BROWSER, "v3-11-from-parent-2026-12-31-220707.png"),
        "err": os.path.join(BROWSER, "v3-12-state-error-b-2026-12-31-220738.png"),
        "mobile": os.path.join(ROOT, "repo/static/mobile-390.png"),
    }
    mobile_img = Image.open(shots["mobile"]).convert("RGB")

    scenes = [
        {"kind": "card", "dur": 4.0, "big": "몇 헤르츠", "lines": [
            "AI가 1위로 뽑은 보청기, 부모님은 몇 Hz부터 안 들리는가",
            "GenRank.com 개발·영상 공모전 2027 · 개발 트랙 · myeot-hz.deed.page"],
         "subs": [(0.0, 4.0, "GenRank.com 개발·영상 공모전 2027 — 개발 트랙 출품작 「몇 헤르츠」 (v2 업그레이드)")]},
        {"kind": "shot", "img": shots["home"], "dur": 8.0, "zto": 0.03, "label": "첫 화면 — 두 버튼 + 뉴스 헤드라인",
         "subs": [(0.2, 4.0, "첫 화면 상단에 [이어폰 끼고 60초 검사 시작]과 [소리 없이 데이터로 바로 보기]."),
                  (4.0, 8.0, "뉴스 헤드라인: GenRank.com 2026-12-27 주 답 24편 중 ‘청력검사’ 14편(25회) vs Hz 숫자 0편.")]},
        {"kind": "shot", "img": shots["quick"], "dur": 8.0, "zto": 0.04, "label": "소리 없이 데이터로 — 빠른 버튼 + 8,000 Hz 상담 카드",
         "subs": [(0.2, 4.0, "이어폰 없이도 [부모님 8,000 Hz]를 누르면 그 한계에 맞춘 상담 카드가 바로 열립니다."),
                  (4.0, 8.0, "부모님을 언급한 AI 답 9편만 따로 세어 청력검사 7/9 · 보조금 7/9 · 가격 3/9, 브랜드·질문·원문 링크까지.")]},
        {"kind": "shot", "img": shots["run"], "dur": 6.5, "zto": 0.05, "label": "검사 — 12,000 Hz",
         "subs": [(0.2, 3.2, "이어폰을 끼고 [검사 시작] — 4,000 Hz부터 1.5초씩 고음을 올려 보냅니다."),
                  (3.2, 6.5, "들리면 [들려요], 처음 ‘안 들려요’는 같은 소리를 한 번 더 들려주고 확인합니다.")]},
        {"kind": "shot", "img": shots["result"], "dur": 8.0, "zto": 0.035, "label": "결과 + 이 한계에 맞춘 상담 카드",
         "subs": [(0.2, 4.0, "고음 한계 12,000 Hz · 50대 참고 구간 — 그 아래에 이 한계에 맞춘 상담 카드가 붙습니다."),
                  (4.0, 8.0, "이 한계(12,000 Hz)를 숫자로 말한 AI 답 0/24편 · 청력검사 14/24편 · 지난 검사와의 차이도 저장됩니다.")]},
        {"kind": "shot", "img": shots["actions"], "dur": 6.0, "zto": 0.04, "label": "AI별 검증표 · 브랜드 · 보조금 · 물어볼 세 가지",
         "subs": [(0.2, 3.2, "AI 6곳별 청력검사·보조금·가격·Hz 검증표, 상위 브랜드 순위와 AI 답 언급, 보조금 확인 포인트."),
                  (3.2, 6.0, "상담 때 물어볼 세 가지 · 상담 카드 인쇄 · 부모님께 보내기 · 3개월 뒤 다시(.ics).")]},
        {"kind": "shot", "img": shots["from"], "dur": 5.0, "zto": 0.03, "label": "받은 사람 — ?from=8000",
         "subs": [(0.2, 5.0, "받은 링크에는 보낸 분의 한계(8,000 Hz)가 붙어 있고, 같은 자리에서 내 한계를 잽니다.")]},
        {"kind": "shot", "img": shots["findings"], "dur": 8.5, "zto": 0.045, "label": "발견 — 24편 중 14편, Hz 숫자는 0편 + 질문별 원문 링크",
         "subs": [(0.2, 4.2, "GenRank.com 2026-12-27 주 ‘보청기’ 질문 4개, AI 6곳의 답 24편 중 14편(25번)이 ‘청력검사’를 말했습니다."),
                  (4.2, 8.5, "그런데 몇 Hz인지 숫자를 말한 답은 0편. 질문 4개마다 GenRank.com 원문 주소를 글자로 보이는 링크로 답니다.")]},
        {"kind": "shot", "img": shots["ranking"], "dur": 6.0, "zto": 0.04, "label": "브랜드별 GenRank.com 원문 링크",
         "subs": [(0.2, 6.0, "1 Phonak·2 Oticon·3 Signia·4 Starkey — 1~4위 10주 고착, 국민건강보험공단 24→15위. 브랜드마다 원문 링크.")]},
        {"kind": "shot", "img": shots["category"], "dur": 5.0, "zto": 0.04, "label": "순위 40위 + 질문 4개",
         "subs": [(0.2, 5.0, "보청기 193개 가운데 40위까지. 순위·점수·지난주 변화와 GenRank.com 브랜드 원문 링크를 함께 적었습니다.")]},
        {"kind": "shot", "img": shots["question"], "dur": 5.0, "zto": 0.03, "label": "질문 페이지 — AI 답 6편 전문",
         "subs": [(0.2, 5.0, "질문 4개에는 AI 6곳의 답 전문과 인용, 측정 주, GenRank.com 원문 링크가 붙어 있습니다.")]},
        {"kind": "shot", "img": shots["hz"], "dur": 5.0, "zto": 0.03, "label": "결과 주소 /hz/12000/ — 맞춤 상담 카드 포함",
         "subs": [(0.2, 5.0, "결과마다 따로 열리는 주소 /hz/12000/ — 그 한계에 맞춘 상담 카드가 정적 HTML로 들어 있습니다.")]},
        {"kind": "mobile", "img": mobile_img, "dur": 5.5, "label": "휴대전화 390 × 844",
         "subs": [(0.2, 5.5, "390×844 실제 휴대전화 화면 — 홈과 /hz/12000/ 상담 카드. 반응형 @media 768px·480px 규칙.")]},
        {"kind": "shot", "img": shots["err"], "dur": 5.0, "zto": 0.03, "label": "느림 · 실패 · 빈 결과 안내",
         "subs": [(0.2, 5.0, "데이터를 못 받으면 지난 스냅샷을 보여 주며 알립니다 — ?state=error·slow·empty로 확인.")]},
        {"kind": "card", "dur": 5.5, "title": "매주 일요일 새 측정 주로 다시 빌드합니다", "lines": [
            "사이트 https://myeot-hz.deed.page",
            "소스 https://github.com/qkrdudtls3024-hub/myeot-hz",
            "데이터 출처: GenRank.com API v2 · 2026-12-27 주 · 방법론 7.3 (한국 지수)",
            "참고: Rodríguez Valiente(2015) · Wang 등(2021) · 글꼴 Gowun Batang·Pretendard(OFL)"],
         "subs": [(0.0, 5.5, "출처: GenRank.com — 폰으로 잰 고음 한계와 AI 6곳이 보청기를 부른 24편이 상담 카드 하나로 엮입니다")]},
    ]

    # 장면별 시작 시각 → 검사 장면(인덱스 2)에만 실제 고음 cue
    starts = []
    acc = 0.0
    for sc in scenes:
        starts.append(acc); acc += sc["dur"]
    total = acc
    cues = []
    run_start = starts[3]
    cues.append((run_start + 0.25, 4000, 1.2))
    cues.append((run_start + 0.85, 8000, 1.2))
    make_audio(total, cues)

    prepared = []
    for sc in scenes:
        sc = dict(sc)
        if sc["kind"] == "shot":
            sc["img"] = base_shot(sc["img"])
        prepared.append(sc)

    total_frames = sum(int(round(s["dur"] * FPS)) for s in prepared)
    print("total frames", total_frames, "≈", round(total_frames / FPS, 1), "s")

    silent = os.path.join(ROOT, "_demo_silent.mp4")
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", silent]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    n = 0
    for sc in prepared:
        fr = int(round(sc["dur"] * FPS))
        for i in range(fr):
            img = frame_for(sc, i / FPS)
            p.stdin.write(img.tobytes())
            n += 1
    p.stdin.close()
    rc = p.wait()
    print("ffmpeg video rc", rc, "frames", n)
    # 소리 합치기
    subprocess.run(["ffmpeg", "-y", "-i", silent, "-i", AUDIO, "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
                    "-shortest", "-movflags", "+faststart", OUT], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in (silent, AUDIO):
        try: os.remove(f)
        except OSError: pass
    print("OUT", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
