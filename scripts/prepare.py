"""Split Google's version tests into two halves by a hash of each line. Half two stays unread until the rules are frozen."""
import hashlib, json, pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
FILES = {"debian": "debian", "rpm": "redhat", "alpine": "alpine", "maven": "maven", "pypi": "pypi", "rubygems": "rubygems",
         "packagist": "packagist", "cran": "cran", "semver": "semver", "nuget": "nuget"}
out = {"one": [], "two": []}
for system, file in FILES.items():
    seen = set()
    for line in (DATA / f"ver_{file}-versions.txt").read_text().splitlines():
        p = line.split()
        if line.startswith(("#", "//")) or len(p) != 3 or p[1] not in "<=>":
            continue
        if tuple(p) in seen:
            continue
        seen.add(tuple(p))
        # the same two versions the other way round must land in the same half
        h = hashlib.sha256((system + " ".join(sorted((p[0], p[2])))).encode()).hexdigest()
        out["two" if int(h, 16) % 2 else "one"].append([system, *p])
for k, v in out.items():
    (DATA / f"half-{k}.json").write_text(json.dumps(v))
    print(k, len(v), {s: sum(x[0] == s for x in v) for s in FILES})
