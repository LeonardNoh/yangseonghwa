#!/usr/bin/env python3
"""웹·앱 업로드용 배포 파일을 만든다.

  python3 tools/build_web_zip.py [출력폴더]     # 기본: dist/

만드는 것:
  yangseonghwa.zip                 Claude(웹·데스크톱·모바일)와 ChatGPT에 올리는 스킬 zip.
                                 이름이 버전마다 같아 README의 "최신 버전 받기" 링크
                                 (releases/latest/download/yangseonghwa.zip)가 늘 최신을 가리킨다
  yangseonghwa-v<버전>.zip          같은 파일, 버전을 붙인 이름(보관용)
                                 zip 맨 위에 yangseonghwa/ 폴더 하나, 그 안에 SKILL.md (claude.ai 업로드 규칙)
  yangseonghwa-chatgpt-instructions.txt  ChatGPT 개인 요금제에서 프로젝트 지침에 붙여 넣을 글
                                 (원본 web/ChatGPT_프로젝트_지침.txt. 릴리스 파일 이름은 한글이 바뀌지 않게 영문)

릴리스(v0.1.1 등)를 만들면 .github/workflows/release-web-zip.yml이 이 스크립트를 돌려 두 파일을 릴리스에 붙인다.
"""
import json
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "plugins", "yangseonghwa", "skills", "yangseonghwa")
건너뜀 = {"__pycache__", ".DS_Store", "Thumbs.db"}


def 버전():
    with open(os.path.join(ROOT, "plugins", "yangseonghwa", ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def 검사():
    with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
        글 = f.read()
    m = re.match(r"^---\n(.*?)\n---\n", 글, re.S)
    assert m, "SKILL.md 앞머리(---)가 없습니다"
    앞 = dict(줄.split(":", 1) for 줄 in m.group(1).splitlines() if ":" in 줄)
    이름 = 앞.get("name", "").strip()
    설명 = 앞.get("description", "").strip()
    assert 이름 == os.path.basename(SKILL), f"name({이름})이 폴더 이름과 다릅니다"
    assert re.fullmatch(r"[a-z0-9-]{1,64}", 이름), "name은 영문 소문자·숫자·하이픈 64자 이하"
    assert 0 < len(설명) <= 1024, f"description 길이 {len(설명)}자 (1~1024)"
    assert "<" not in 설명 and ">" not in 설명, "description에 꺾쇠(<, >)를 쓸 수 없습니다"


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist"))
    os.makedirs(out, exist_ok=True)
    검사()
    v = 버전()
    zip경로 = os.path.join(out, f"yangseonghwa-v{v}.zip")
    개수 = 0
    with zipfile.ZipFile(zip경로, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(SKILL):
            dirs[:] = sorted(d for d in dirs if d not in 건너뜀)
            for 이름 in sorted(files):
                if 이름 in 건너뜀 or 이름.endswith(".pyc"):
                    continue
                p = os.path.join(root, 이름)
                z.write(p, os.path.join("yangseonghwa", os.path.relpath(p, SKILL)).replace(os.sep, "/"))
                개수 += 1
    shutil.copyfile(zip경로, os.path.join(out, "yangseonghwa.zip"))
    지침 = os.path.join(out, "yangseonghwa-chatgpt-instructions.txt")
    shutil.copyfile(os.path.join(ROOT, "web", "ChatGPT_프로젝트_지침.txt"), 지침)
    크기 = os.path.getsize(zip경로)
    assert 크기 < 30 * 1024 * 1024, "30MB를 넘으면 claude.ai에 올릴 수 없습니다"
    json.dump({"버전": v, "zip": zip경로, "파일수": 개수, "크기MB": round(크기 / 1048576, 2), "지침": 지침},
              sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
