"""Check real advisories: advisories.py one|two

GitHub's reviewed advisories, as OSV serves them, give a range and also list the
affected versions one by one. For each package, every version that any of its
advisories lists is tried against every range. Packages are split in two by a
hash of the name. At most 40 versions per range are tried, picked by hash.
"""
import collections, hashlib, json, pathlib, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from study import METHODS, number_split, one_rule, python_for_all  # noqa: E402
from versionorder import affected, rules  # noqa: E402

h = lambda s: int(hashlib.sha256(s.encode()).hexdigest(), 16)


def simple(f, system, version, events):
    """The same range walk with a simpler order. None when it cannot compare."""
    inside = False
    for e in events:
        for k, v in e.items():
            s = 1 if v == "0" else f(system, version, v)
            if s is None:
                return None
            if k == "introduced" and s >= 0:
                inside = True
            if k == "fixed" and s >= 0 or k == "last_affected" and s > 0:
                inside = False
    return inside


def name_it(got, want):
    return "declined" if got is None else "right" if got == want else "missed" if want else "false alarm"


part, out, wrong = sys.argv[1], {}, collections.defaultdict(list)
for eco in ("PyPI", "Maven", "RubyGems", "NuGet", "Packagist"):
    system = rules.system(eco)
    pk = collections.defaultdict(list)
    with zipfile.ZipFile(ROOT / "data" / "osv" / f"{eco}.zip") as z:
        for n in z.namelist():
            if not n.startswith("GHSA-"):
                continue
            r = json.loads(z.read(n))
            if r.get("withdrawn"):
                continue
            for a in r.get("affected", []):
                name, eco2 = a["package"]["name"], a["package"]["ecosystem"]
                ev = [x["events"] for x in a.get("ranges", []) if x["type"] == "ECOSYSTEM"]
                if eco2 == eco and a.get("versions") and len(ev) == 1 and (h(name) % 2 == 1) == (part == "two"):
                    pk[name].append((r["id"], ev[0], set(a["versions"])))
    tally = collections.Counter(); res = {m: collections.Counter() for m in ["versionorder", "one rule for all", "number split", "packaging for all"]}
    for name, advs in pk.items():
        everything = sorted(set().union(*(v for _, _, v in advs)), key=lambda v: h(name + v))
        for gid, events, listed in advs:
            tally["ranges"] += 1
            try:
                text = affected.from_events(system, events)
            except rules.NotAVersion:
                text = None
            for v in everything[:40]:
                want = v in listed
                tally["checks"] += 1; tally["affected"] += want
                got = affected.check(system, v, text)["affected"] if text else None
                res["versionorder"][name_it(got, want)] += 1
                answers = [got]
                if got is not None and got != want and len(wrong[eco]) < 4000:
                    wrong[eco].append([name, gid, v, text, "listed" if want else "not listed"])
                for m, f in (("one rule for all", one_rule), ("number split", number_split), ("packaging for all", python_for_all)):
                    g = simple(f, system, v, events)
                    res[m][name_it(g, want)] += 1
                    answers.append(g)
                if set(answers) - {None} == {True} and not want:
                    tally["every method says affected, list says no"] += 1
    out[eco] = {"packages": len(pk), **tally, **{m: {k: c[k] for k in ("right", "missed", "false alarm", "declined")} for m, c in res.items()}}
    print(eco, json.dumps(out[eco]))
(ROOT / "study" / f"advisories-{part}.json").write_text(json.dumps(out, indent=1) + "\n")
(ROOT / "data" / f"wrong-{part}.json").write_text(json.dumps(wrong))
