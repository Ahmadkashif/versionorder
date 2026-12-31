"""Score the rules and simpler methods on one half of Google's version tests: study.py one|two"""
import collections, json, pathlib, re, sys
from itertools import zip_longest

from packaging.version import InvalidVersion, Version

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from versionorder import rules  # noqa: E402

PRE = {"dev", "alpha", "a", "beta", "b", "milestone", "m", "pre", "preview", "rc", "cr", "snapshot", "c"}


def ours(s, a, b):
    try:
        return rules.compare(s, a, b)[0]
    except rules.NotAVersion:
        return None


def split(v):
    return [int(x) if x.isdigit() else x for x in re.findall(r"\d+|[a-z]+", v.lower())]


def number_split(s, a, b):
    try:
        return rules.sign(split(a), split(b))
    except TypeError:
        return None


def one_rule(s, a, b):
    """One sensible rule for every system: numbers, a word for a test version comes before the release, other words after."""
    a, b = (re.sub(r"^v", "", x.lower()).partition("+")[0] for x in (a, b))
    key = lambda x: (3, x, "") if isinstance(x, int) else (0, 0, x) if x in PRE else (2, 0, x)
    for x, y in zip_longest(split(a), split(b)):
        kx, ky = ((1, 0, "") if z is None or z == 0 and (x is None or y is None) else key(z) for z in (x, y))
        if kx != ky:
            return rules.sign(kx, ky)
    return 0


def python_for_all(s, a, b):
    try:
        return rules.sign(Version(a), Version(b))
    except InvalidVersion:
        return None


METHODS = {"versionorder": ours, "one rule for all": one_rule, "number split": number_split, "packaging for all": python_for_all}
if __name__ == "__main__":
    part = sys.argv[1]
    rows = json.loads((ROOT / "data" / f"half-{part}.json").read_text())
    out = {"part": part, "lines": len(rows), "systems": {}}
    for s in rules.RULES:
        mine = [r for r in rows if r[0] == s]
        got = {"lines": len(mine)}
        for name, f in METHODS.items():
            ans = [f(s, a, b) for _, a, o, b in mine]
            want = ["<=>".index(o) - 1 for _, a, o, b in mine]
            got[name] = {"right": sum(x == w for x, w in zip(ans, want)), "declined": sum(x is None for x in ans)}
            if name == "versionorder":
                got["disagreements"] = [f"{a} {o} {b}" for (_, a, o, b), x, w in zip(mine, ans, want) if x is not None and x != w]
                got["declined_lines"] = [f"{a} {o} {b}" for (_, a, o, b), x in zip(mine, ans) if x is None]
        out["systems"][s] = got
    out["total"] = {m: {k: sum(v[m][k] for v in out["systems"].values()) for k in ("right", "declined")} for m in METHODS}
    (ROOT / "study").mkdir(exist_ok=True)
    (ROOT / "study" / f"half-{part}.json").write_text(json.dumps(out, indent=1) + "\n")
    for s, v in out["systems"].items():
        print(f"{s:10} {v['lines']:4}", {m: tuple(v[m].values()) for m in METHODS})
        print("   wrong", v["disagreements"], "\n   declined", v["declined_lines"][:40])
    print(out["total"], out["lines"])
