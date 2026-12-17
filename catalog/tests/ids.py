"""기능 · 테스트 ID 검사의 공통 로직(테스트 아님).

`notes/FEATURE_MAP.md`의 표와 `<앱>/tests/test_*.py`의 `# 기능: … · F-… · T-…` 주석을 읽어,
형식 · 중복 · 대조가 어긋난 곳을 메시지 목록으로 돌려준다. 빈 목록이면 통과다.
"""

import re
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
MAP_FILE = APP_DIR / "notes" / "FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
F_ID = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
T_ID = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
TEST_ENTRY = re.compile(r"^(\S+)\s*→\s*(\S+)$")
PROBLEM = re.compile(r"문제\s*(\d+)")
COMMENT = re.compile(r"^\s*#\s*기능:.*·\s*(F-\S+)\s*·\s*(T-\S+)\s*$")
DEF = re.compile(r"^\s*def\s+(test_\w+)\s*\(")


def read_map(path=MAP_FILE):
    """표 행 → [{"line", "f_id", "code", "tests": [(T ID, 이름 또는 None)], "problem"}]. 「공용」 행은 뺀다."""
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[0] in ("기능 ID", "공용") or cells[0].startswith("---"):
            continue
        tests = []
        for part in re.split(r"<br\s*/?>", cells[3]):
            part = part.strip()
            if not part or part == "—":
                continue
            match = TEST_ENTRY.match(part)
            tests.append((match.group(1), match.group(2)) if match else (part, None))
        problem = PROBLEM.search(cells[4])
        rows.append({
            "line": number,
            "f_id": cells[0],
            "code": cells[2],
            "tests": tests,
            "problem": int(problem.group(1)) if problem else None,
        })
    return rows


def _test_files(app):
    return sorted((APP_DIR / app / "tests").glob("test_*.py"))


def read_comments(app):
    """`def test_…` 바로 위 `# 기능: … · F-… · T-…` 주석 → [(파일, 줄, 함수 이름, F ID, T ID)]."""
    found = []
    for file in _test_files(app):
        lines = file.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            match = COMMENT.match(line)
            if not match:
                continue
            for later in range(index + 1, len(lines)):
                text = lines[later].strip()
                if not text or text.startswith("#") or text.startswith("@"):
                    continue
                name = DEF.match(lines[later])
                if name:
                    found.append((file.name, index + 1, name.group(1), match.group(1), match.group(2)))
                break
    return found


def read_test_names(app):
    """앱 테스트 파일에 실제로 있는 테스트 함수 이름 집합."""
    names = set()
    for file in _test_files(app):
        for line in file.read_text(encoding="utf-8").splitlines():
            match = DEF.match(line)
            if match:
                names.add(match.group(1))
    return names


def check_format(rows):
    errors = []
    for row in rows:
        where = f"FEATURE_MAP.md:{row['line']}"
        f_match = F_ID.match(row["f_id"])
        if not f_match:
            errors.append(f"{where} 기능 ID 형식이 틀리다: {row['f_id']}")
        if row["problem"] is None:
            errors.append(f"{where} 검증 기준 번호에 문제 번호가 없다: {row['f_id']}")
        for t_id, name in row["tests"]:
            t_match = T_ID.match(t_id)
            if not t_match:
                errors.append(f"{where} 테스트 ID 형식이 틀리다: {t_id}")
            elif f_match and (t_match.group(1), t_match.group(2)) != f_match.groups():
                errors.append(f"{where} 테스트 ID {t_id}의 DOMAIN · 번호가 기능 ID {row['f_id']}와 다르다")
            if name is None:
                errors.append(f"{where} 테스트 칸이 `T-… → 이름` 꼴이 아니다: {t_id}")
    return errors


def check_comment_format(comments):
    errors = []
    for file, line, name, f_id, t_id in comments:
        where = f"{file}:{line}"
        f_match, t_match = F_ID.match(f_id), T_ID.match(t_id)
        if not f_match:
            errors.append(f"{where} 주석의 기능 ID 형식이 틀리다: {f_id}")
        if not t_match:
            errors.append(f"{where} 주석의 테스트 ID 형식이 틀리다: {t_id}")
        elif f_match and (t_match.group(1), t_match.group(2)) != f_match.groups():
            errors.append(f"{where} 주석의 테스트 ID {t_id}가 기능 ID {f_id}와 맞지 않는다")
    return errors


def _duplicates(items):
    seen, dup = set(), []
    for item in items:
        if item in seen and item not in dup:
            dup.append(item)
        seen.add(item)
    return dup


def check_duplicates(rows, comments):
    """F · T ID가 매핑 전체에서 한 번씩, 주석 전체에서 한 번씩(주석의 F ID는 한 기능의 여러 테스트가 같이 쓸 수 있다)."""
    errors = []
    for f_id in _duplicates([row["f_id"] for row in rows]):
        errors.append(f"FEATURE_MAP.md에 기능 ID가 둘 이상이다: {f_id}")
    for t_id in _duplicates([t for row in rows for t, _ in row["tests"]]):
        errors.append(f"FEATURE_MAP.md에 테스트 ID가 둘 이상이다: {t_id}")
    for t_id in _duplicates([c[4] for c in comments]):
        where = ", ".join(f"{c[0]}:{c[1]}" for c in comments if c[4] == t_id)
        errors.append(f"주석에 테스트 ID가 둘 이상이다: {t_id} ({where})")
    return errors


def check_crosscheck(rows, comments, app, exempt_problems=()):
    """매핑 ↔ 테스트 대조. exempt_problems에 든 문제의 행은 주석 대조(뒤의 둘)를 면제한다."""
    errors = []
    names = read_test_names(app)
    mapped = {}
    for row in rows:
        for t_id, name in row["tests"]:
            mapped[t_id] = (row, name)
            if name and name not in names:
                errors.append(f"FEATURE_MAP.md:{row['line']} {t_id}의 테스트 {name}이(가) {app}/tests에 없다")
    by_t = {c[4]: c for c in comments}
    for file, line, name, f_id, t_id in comments:
        if t_id not in mapped:
            errors.append(f"{file}:{line} 주석의 {t_id}가 매핑에 없다")
            continue
        row, mapped_name = mapped[t_id]
        if mapped_name != name:
            errors.append(f"{file}:{line} 주석의 {t_id}는 {name} 위에 있지만 매핑은 {mapped_name}이다")
        if row["f_id"] != f_id:
            errors.append(f"{file}:{line} 주석의 기능 ID {f_id}가 매핑의 {row['f_id']}와 다르다({t_id})")
    for t_id, (row, name) in mapped.items():
        if row["problem"] in exempt_problems:
            continue
        if t_id not in by_t:
            errors.append(f"FEATURE_MAP.md:{row['line']} {t_id}({name}) 위에 `# 기능: … · {row['f_id']} · {t_id}` 주석이 없다")
    return errors


def run_checks(problems, app, exempt_problems=()):
    """매핑 전체 형식 · 중복 + 그 문제들의 행과 앱 테스트 주석 대조 → 메시지 목록."""
    all_rows = read_map()
    comments = read_comments("catalog") + read_comments("reservations")
    errors = check_format(all_rows) + check_comment_format(comments) + check_duplicates(all_rows, comments)
    rows = [row for row in all_rows if row["problem"] in problems]
    errors += check_crosscheck(rows, read_comments(app), app, exempt_problems)
    return errors
