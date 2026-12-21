#!/usr/bin/env python3
"""사건 zip: 사건 폴더 하나를 zip 파일 하나로 묶고, 받은 zip을 다시 사건 폴더로 푼다

Claude·ChatGPT 웹과 모바일 앱처럼 대화가 끝나면 작업 공간의 파일이 사라지는 환경에서 쓴다.
사건 하나 = 사건_<사건번호>.zip 하나. 사용자는 이 zip을 내려받아 보관하고, 다음 대화에 올려 이어서 작업한다.

사용법:
  python3 사건묶음.py 풀기 <사건.zip> [<작업폴더>]     # 사건 폴더 경로를 알려 줌(작업폴더 기본: zip 옆)
  python3 사건묶음.py 묶기 <사건폴더> [<출력.zip>]     # 기본 출력: 사건폴더 옆 사건_<사건번호>.zip

- zip 안 맨 위에는 사건_<사건번호>/ 폴더 하나가 있다. 사용자가 폴더 안 파일만 묶어 올렸거나
  사건기록.json 하나만 올려도 풀 수 있다(사건기록.json이 있는 곳을 사건 폴더로 본다).
- 풀 때 zip 밖으로 나가는 경로(../, 절대경로)는 건너뛴다.
- 파일 이름은 UTF-8로 저장한다(Windows 10 이상, macOS 기본 압축 풀기에서 한글 이름이 그대로 보인다).
"""
import argparse
import json
import os
import shutil
import sys
import zipfile

건너뛸이름 = {".DS_Store", "Thumbs.db", "desktop.ini"}


def 안전이름(s):
    return "".join(ch if ch not in '\\/:*?"<>|' else "_" for ch in str(s)).strip() or "사건"


def _이름_고치기(info):
    """UTF-8 표시가 없는 zip의 한글 이름을 되살린다(한국어 Windows는 CP949로 적는다)."""
    이름 = info.filename
    if info.flag_bits & 0x800:
        return 이름
    try:
        원바이트 = 이름.encode("cp437")
    except UnicodeEncodeError:
        return 이름
    for 인코딩 in ("utf-8", "cp949"):   # Linux·macOS의 zip은 표시 없이 UTF-8로 적기도 한다
        try:
            return 원바이트.decode(인코딩)
        except UnicodeDecodeError:
            continue
    return 이름


def 풀기(zip경로, 작업폴더=None):
    zip경로 = os.path.abspath(zip경로)
    작업폴더 = os.path.abspath(작업폴더 or os.path.dirname(zip경로))
    os.makedirs(작업폴더, exist_ok=True)
    stem = os.path.splitext(os.path.basename(zip경로))[0]
    with zipfile.ZipFile(zip경로) as z:
        항목 = []
        for info in z.infolist():
            이름 = _이름_고치기(info).replace("\\", "/")
            부분 = [p for p in 이름.split("/") if p not in ("", ".")]
            if not 부분 or ".." in 부분 or 이름.startswith("/") or ":" in 부분[0]:
                continue
            if 부분[0] == "__MACOSX" or 부분[-1] in 건너뛸이름:
                continue
            항목.append((info, 부분))
        # 맨 위가 폴더 하나면 그 폴더가 사건 폴더. 아니면 zip 이름으로 폴더를 만든다.
        맨위 = {p[0] for _, p in 항목}
        한폴더 = len(맨위) == 1 and all(len(p) > 1 or i.is_dir() for i, p in 항목)
        기준 = 작업폴더 if 한폴더 else os.path.join(작업폴더, 안전이름(stem if stem.startswith("사건_") else f"사건_{stem}"))
        for info, 부분 in 항목:
            대상 = os.path.join(기준, *부분)
            if not os.path.abspath(대상).startswith(os.path.abspath(기준) + os.sep):
                continue
            if info.is_dir() or info.filename.endswith("/"):
                os.makedirs(대상, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(대상), exist_ok=True)
            with z.open(info) as src, open(대상, "wb") as dst:
                shutil.copyfileobj(src, dst)
    사건폴더 = os.path.join(작업폴더, next(iter(맨위))) if 한폴더 else 기준
    # 사건기록.json이 더 깊은 곳에 있으면 그곳을 사건 폴더로 본다.
    if not os.path.exists(os.path.join(사건폴더, "사건기록.json")):
        for root, _, files in os.walk(사건폴더):
            if "사건기록.json" in files:
                사건폴더 = root
                break
    return 사건폴더


def 묶기(사건폴더, 출력=None):
    사건폴더 = os.path.abspath(사건폴더).rstrip(os.sep)
    if not os.path.isdir(사건폴더):
        raise SystemExit(f"사건 폴더가 없습니다: {사건폴더}")
    폴더이름 = os.path.basename(사건폴더)
    기록 = os.path.join(사건폴더, "사건기록.json")
    if os.path.exists(기록):
        with open(기록, encoding="utf-8") as f:
            번호 = json.load(f).get("사건번호")
        if 번호:
            폴더이름 = f"사건_{안전이름(번호)}"
    출력 = os.path.abspath(출력 or os.path.join(os.path.dirname(사건폴더), f"{폴더이름}.zip"))
    os.makedirs(os.path.dirname(출력), exist_ok=True)
    임시 = 출력 + ".tmp"
    개수 = 0
    with zipfile.ZipFile(임시, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo(폴더이름 + "/"), "")
        for root, dirs, files in os.walk(사건폴더):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            상대root = os.path.relpath(root, 사건폴더)
            접두 = 폴더이름 if 상대root == "." else f"{폴더이름}/{상대root.replace(os.sep, '/')}"
            if 상대root != "." and not files and not dirs:
                z.writestr(zipfile.ZipInfo(접두 + "/"), "")   # 빈 폴더(사진/, 도면/)도 남긴다
            for 이름 in sorted(files):
                p = os.path.join(root, 이름)
                if 이름 in 건너뛸이름 or 이름.endswith(".tmp") or os.path.abspath(p) in (출력, 임시):
                    continue
                z.write(p, f"{접두}/{이름}")
                개수 += 1
    os.replace(임시, 출력)
    return {"zip": 출력, "파일수": 개수, "크기": os.path.getsize(출력)}


def main(argv=None):
    p = argparse.ArgumentParser(description="사건 폴더 ↔ 사건 zip")
    sub = p.add_subparsers(dest="명령", required=True)
    a1 = sub.add_parser("풀기")
    a1.add_argument("zip")
    a1.add_argument("작업폴더", nargs="?")
    a2 = sub.add_parser("묶기")
    a2.add_argument("사건폴더")
    a2.add_argument("출력", nargs="?")
    a = p.parse_args(argv)
    if a.명령 == "풀기":
        결과 = {"사건폴더": 풀기(a.zip, a.작업폴더)}
    else:
        결과 = 묶기(a.사건폴더, a.출력)
    json.dump(결과, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
