"""Run the plain cases of Maven's own ComparableVersionTest.java against our Maven rules."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from versionorder.rules import maven  # noqa: E402

src = (ROOT / "data" / "ComparableVersionTest.java").read_text()
cases = []
for kind, a, b in re.findall(r'check(VersionsOrder|VersionsEqual|VersionsHaveSameOrder)\(\s*"([^"]*)",\s*"([^"]*)"\)', src):
    cases.append((a, -1 if kind == "VersionsOrder" else 0, b))
for body in re.findall(r'(?:VERSIONS_\w+ = |checkVersionsOrder\(new String\[\] )\{([^}+]*)\}', src):
    v = re.findall(r'"([^"]*)"', body)
    cases += [(v[i], -1, v[j]) for i in range(len(v)) for j in range(i + 1, len(v))]
bad = [c for c in cases if maven(c[0], c[2])[0] != c[1]]
print(len(cases), "cases,", len(cases) - len(bad), "right")
for c in bad:
    print("  ", c)
