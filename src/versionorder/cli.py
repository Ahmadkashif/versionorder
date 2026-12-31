"""versionorder check | compare | sort | list | demo"""
import argparse
import csv
import json
import re
import sys
from functools import cmp_to_key
from pathlib import Path

from . import affected, page
from .rules import RULES, SOURCES, NotAVersion, system

EXAMPLE = Path(__file__).parent / "example"
BOARD = ["1.0-rc1", "1.0-1", "1.0", "1.0.0", "1.0a", "1.0.1"]
WORD = {True: "affected", False: "not affected", None: "can't tell"}


def number_split(name, a, b):
    """The usual shortcut, for the demo's comparison: split into numbers and words, compare as lists."""
    p, q = ([int(x) if x.isdigit() else x for x in re.findall(r"\d+|[a-z]+", v.lower())] for v in (a, b))
    try:
        return (p > q) - (p < q)
    except TypeError:
        return None


def shortcut(name, installed, text):
    for group in affected.parse(text):
        got = [1 if v == "0" else number_split(name, installed, v) for _, v in group]
        if None in got:
            return None
        if all(affected.OPS[op](s) for (op, _), s in zip(group, got)):
            return True
    return False


def check_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    need = {"system", "installed", "affected"}
    if not rows or not need <= set(rows[0]):
        raise ValueError(f"{path} needs a heading row with system, installed and affected")
    out = []
    for i, r in enumerate(rows, 2):
        try:
            got = affected.check(r["system"] or "", (r["installed"] or "").strip(), r["affected"] or "")
        except KeyError:
            raise ValueError(f"{path} line {i}: unknown system '{r['system']}'") from None
        except affected.BadRange:
            raise ValueError(f"{path} line {i}: cannot read the range '{r['affected']}'") from None
        out.append({**r, "range": r["affected"], **got})
    return out


def order(name, versions):
    """Versions in order, grouped when equal, and the ones the system does not accept."""
    rule, good, bad = RULES[system(name)], [], []
    for v in versions:
        try:
            rule(v, v)
            good.append(v)
        except NotAVersion:
            bad.append(v)
    groups = []
    for v in sorted(good, key=cmp_to_key(lambda a, b: rule(a, b)[0])):
        if groups and rule(groups[-1][0], v)[0] == 0:
            groups[-1].append(v)
        else:
            groups.append([v])
    return groups, bad


def code(answers):
    return 1 if True in answers else 3 if None in answers else 0


def show(rows):
    for r in rows:
        print(f"{WORD[r['affected']]:13} {r['system']}  {r.get('package') or ''} {r['installed']}")
        for w in r["why"]:
            print(f"{'':13} {w}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="versionorder", description="Is this version affected? Answered by the package system's own version rules.")
    sub = p.add_subparsers(dest="do", required=True)
    c = sub.add_parser("check", help="check one installed version against a range")
    c.add_argument("system"); c.add_argument("installed"); c.add_argument("range", help="such as '>=1.0 <1.4.2 || >=2.0 <2.0.3'")
    c = sub.add_parser("compare", help="say which of two versions is higher, and why")
    c.add_argument("system"); c.add_argument("a"); c.add_argument("b")
    c = sub.add_parser("sort", help="put versions in order")
    c.add_argument("system"); c.add_argument("versions", nargs="+")
    c = sub.add_parser("list", help="check a CSV with system, installed and affected columns")
    c.add_argument("csv")
    sub.add_parser("systems", help="list the systems and where their rules come from")
    c = sub.add_parser("demo", help="run the example and write demo/index.html")
    c.add_argument("--out", default="demo/index.html")
    a = p.parse_args(argv)
    try:
        if a.do == "systems":
            for name, url in SOURCES.items():
                print(f"{name:10} {url}")
            return 0
        if a.do == "compare":
            s, why = RULES[system(a.system)](a.a, a.b)
            print(f"{a.a} {'<=>'[s + 1]} {a.b}\n{why}")
            return 0
        if a.do == "sort":
            groups, bad = order(a.system, a.versions)
            print(" < ".join(" = ".join(g) for g in groups))
            if bad:
                print("not valid here: " + ", ".join(bad))
            return 3 if bad else 0
        if a.do == "check":
            rows = [{"system": a.system, "installed": a.installed, **affected.check(a.system, a.installed, a.range)}]
        elif a.do == "list":
            rows = check_rows(a.csv)
        else:
            rows = check_rows(EXAMPLE / "installed.csv")
        show(rows)
        if a.do == "demo":
            board = [(n, *order(n, BOARD)) for n in RULES]
            quick = [shortcut(r["system"], r["installed"], r["range"]) for r in rows]
            page.write(Path(a.out), board, rows, quick, json.loads((EXAMPLE / "scores.json").read_text()))
            print(f"\nWrote {a.out}")
            return 0
        return code([r["affected"] for r in rows])
    except NotAVersion as e:
        print(f"'{e}' is not a valid {system(a.system)} version", file=sys.stderr)
        return 3
    except KeyError as e:
        print(f"unknown system {e}. Try: {', '.join(RULES)}", file=sys.stderr)
    except affected.BadRange as e:
        print(f"cannot read the range '{e}'", file=sys.stderr)
    except (OSError, ValueError) as e:
        print(e, file=sys.stderr)
    return 2
