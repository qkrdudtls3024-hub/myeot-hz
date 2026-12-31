#!/usr/bin/env python3
"""dist/ 의 모든 HTML·JS·CSS 에 실제로 나오는 글자만 추려 웹 글꼴(woff2)을 만든다.
용량: 22MB 원본 → 1MB 안팎. 글꼴: Gowun Batang·Pretendard (OFL)."""
import glob, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
chars = set()
for pat in ("dist/**/*.html", "static/app.js", "static/style.css"):
    for fp in glob.glob(pat, recursive=True):
        try:
            chars |= set(open(fp, encoding="utf-8").read())
        except Exception:
            pass
# 기본 아스키·숫자·문장부호·자주 쓰는 기호를 늘 넣는다
chars |= set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?()[]{}<>+-=/%&@#'\"·—–…×·‘’“”~*_|\\^$")
chars |= set("가나다라마바사아자차카타파하힣ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ")
text = "".join(sorted(c for c in chars if c.strip() or c == " "))
os.makedirs("dist/static/fonts", exist_ok=True)
JOBS = [
    ("static/fonts/Pretendard-Regular.otf", "dist/static/fonts/pretendard-400.woff2"),
    ("static/fonts/Pretendard-SemiBold.otf", "dist/static/fonts/pretendard-600.woff2"),
    ("static/fonts/Pretendard-Bold.otf", "dist/static/fonts/pretendard-700.woff2"),
    ("static/fonts/Pretendard-ExtraBold.otf", "dist/static/fonts/pretendard-800.woff2"),
    ("static/fonts/GowunBatang-Regular.ttf", "dist/static/fonts/gowunbatang-400.woff2"),
    ("static/fonts/GowunBatang-Bold.ttf", "dist/static/fonts/gowunbatang-700.woff2"),
]
for src, dst in JOBS:
    cmd = [sys.executable, "-m", "fontTools.subset", src, "--text=" + text,
           "--flavor=woff2", "--layout-features=*", "--no-hinting", "--desubroutinize", "--output-file=" + dst]
    subprocess.run(cmd, check=True)
    print(dst, os.path.getsize(dst), "bytes")
print("chars:", len(text))
