"""Сверь имена переменных с шаблоном перед запуском. Найди пустые значения и дубли без вывода содержимого переменных."""

import argparse
import json
from pathlib import Path


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


import re


def setup(p):
    p.add_argument("example")
    p.add_argument("candidate")
    p.add_argument("--strict", action="store_true", help="Flag unexpected names")
    p.add_argument("--optional", action="append", default=[], metavar="NAME")


def parse(path, label, issues):
    found = {}
    for i, raw in enumerate(read(path).splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", line)

        def fail():
            raise ValueError(f"Unsupported syntax in {label} at line {i}")

        if not m:
            fail()
        name, value = m.groups()
        if value.startswith(("'", '"')):
            quoted = re.fullmatch(r"""(['"])((?:\\.|(?!\1).)*)\1\s*(?:#.*)?""", value)
            if not quoted:
                fail()
            value = quoted[2]
        elif not value or value.startswith("#") and re.search(r"=\s+#", line):
            value = ""
        else:
            value = re.split(r"\s+#", value, 1)[0].strip()
        if name in found:
            issues.append(
                dict(
                    code="duplicate", file=label, key=name, line=i, first=found[name][0]
                )
            )
        found[name] = (i, bool(value))
    return found


def inspect(a):
    issues = []
    base = parse(a.example, "example", issues)
    local = parse(a.candidate, "candidate", issues)
    if not base:
        raise ValueError("Example contains no keys")
    if set(a.optional) - base.keys():
        raise ValueError("Unknown optional key")
    for key in sorted(base.keys() - set(a.optional)):
        if key not in local:
            issues.append(dict(key=key, code="missing"))
        elif not local[key][1]:
            issues.append(dict(key=key, code="empty"))
    extra = sorted(local.keys() - base.keys())
    if a.strict:
        issues.extend(dict(code="extra", key=k) for k in extra)
    return dict(expected=len(base), extraCount=len(extra), issues=issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    setup(parser)
    args = parser.parse_args()
    try:
        report = inspect(args)
    except (
        OSError,
        UnicodeError,
        RecursionError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        ArithmeticError,
    ) as err:
        print(
            json.dumps(
                {
                    "error": type(err).__name__,
                    "detail": (
                        str(err)
                        if type(err) is ValueError
                        or isinstance(err, json.JSONDecodeError)
                        else "Check input files and format"
                    ),
                },
                ensure_ascii=False,
            )
        )
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
