"""백준허브가 개인 저장소에 올린 풀이를 팀 저장소 규칙에 맞춰 복사한다.

사용법: python sync_to_team.py <개인 저장소> <팀 저장소>
"""
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

MEMBER = "박지원"
KST = timezone(timedelta(hours=9))
PLATFORMS = {
    "BOJ": ("백준", r"acmicpc\.net/problem/(\d+)"),
    "PRG": ("프로그래머스", r"programmers\.co\.kr/learn/courses/30/lessons/(\d+)"),
}


def uploaded_on(repo, path):
    """파일이 마지막으로 커밋된 날짜(KST)."""
    stamp = subprocess.run(
        ["git", "-C", str(repo), "log", "-1", "--format=%ct", "--", str(path.relative_to(repo))],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    return datetime.fromtimestamp(int(stamp), KST).date()


def weeks(team):
    """(시작일, 주차 폴더, 주차 번호, 문제 키 목록)을 최신 주차부터 돌려준다."""
    found = []
    for file in team.glob("????-??-??/problems.yml"):
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
            start = date.fromisoformat(str(data["start_date"]))
            urls = [str(p.get("url") or "") for p in data.get("problems") or []]
        except (yaml.YAMLError, KeyError, ValueError, TypeError, AttributeError) as error:
            print(f"건너뜀: {file} ({error})")
            continue
        keys = [
            f"{prefix}-{match[1]}"
            for url in urls
            for prefix, (_, pattern) in PLATFORMS.items()
            if (match := re.search(pattern, url))
        ]
        found.append((start, file.parent, data.get("week"), keys))
    return sorted(found, key=lambda week: week[0], reverse=True)


def solutions(personal, key):
    """개인 저장소에서 이 문제의 코드 파일을 찾는다. 폴더 이름은 '번호. 제목'."""
    prefix, number = key.split("-")
    for folder in (personal / PLATFORMS[prefix][0]).glob(f"*/{number}.*"):
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.suffix not in (".md", ".txt"):
                yield file


def copy(source, folder):
    """같은 코드가 있으면 넘어가고, 다른 코드는 새 버전으로 보존한다."""
    content = source.read_bytes()
    suffix = source.suffix
    if any(f.read_bytes() == content for f in folder.glob(f"solution*{suffix}")):
        return None
    target, version = folder / f"solution{suffix}", 2
    while target.exists():
        target, version = folder / f"solution_{version}{suffix}", version + 1
    folder.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return target


def sync(personal, team):
    """복사한 (주차 번호, 문제 키) 목록을 돌려준다."""
    copied, done = [], set()
    for start, week_dir, number, keys in weeks(team):
        for key in keys:
            for source in solutions(personal, key):
                # 출제 전에 풀어 둔 코드는 옮기지 않는다. 다시 푼 코드만 가장 최근 주차에 넣는다.
                if source in done or uploaded_on(personal, source) < start:
                    continue
                done.add(source)
                if copy(source, week_dir / MEMBER / key):
                    copied.append((number, key))
    return copied


if __name__ == "__main__":
    personal_repo, team_repo = (Path(arg).resolve() for arg in sys.argv[1:3])
    result = sync(personal_repo, team_repo)
    if result:
        keys = ", ".join(sorted({key.replace("-", " ") for _, key in result}))
        numbers = ", ".join(sorted({str(number) for number, _ in result}))
        message = f"feat: {numbers}주차 {MEMBER} 풀이 제출 ({keys})"
        (team_repo / ".git" / "SYNC_MESSAGE").write_text(message, encoding="utf-8")
        print(message)
    else:
        print("옮길 풀이가 없습니다.")
