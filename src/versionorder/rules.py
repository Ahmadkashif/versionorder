"""Ten ways to order versions. Each compare returns (-1, 0 or 1, why).

Written from each system's published rules, linked in SOURCES. A version that
breaks its system's own format raises NotAVersion instead of getting a guess.
"""
import re
from itertools import zip_longest

SOURCES = {
    "semver": "https://semver.org/#spec-item-11",
    "pypi": "https://packaging.python.org/en/latest/specifications/version-specifiers/",
    "maven": "https://maven.apache.org/pom.html#version-order-specification",
    "rubygems": "https://docs.ruby-lang.org/en/master/Gem/Version.html",
    "nuget": "https://learn.microsoft.com/en-us/nuget/concepts/package-versioning",
    "packagist": "https://getcomposer.org/doc/articles/versions.md",
    "cran": "https://cran.r-project.org/doc/manuals/r-release/R-exts.html",
    "debian": "https://www.debian.org/doc/debian-policy/ch-controlfields.html#version",
    "rpm": "https://rpm-software-management.github.io/rpm/man/rpm-version.7",
    "alpine": "https://github.com/alpinelinux/apk-tools/blob/master/doc/apk-package.5.scd",
}


class NotAVersion(ValueError):
    pass


def sign(a, b):
    return (a > b) - (a < b)


def side(s, a, b, why):
    """Word the reason from the lower side's point of view."""
    return s, why(a, b) if s < 0 else why(b, a)


SAME = "every part that counts is the same"


def number(i, a, b):
    return side(sign(a, b), a, b, lambda x, y: f"number {i}: {x} is lower than {y}")


def numbers(a, b, pad=True):
    """Compare number lists. With pad, missing numbers are zero."""
    for i, (x, y) in enumerate(zip_longest(a, b, fillvalue=0 if pad else None), 1):
        if x is None or y is None:
            return (-1 if x is None else 1), "one stops earlier, and the longer version is higher"
        if x != y:
            return number(i, x, y)
    return None


def labels(a, b, fold=False):
    """Semantic versioning's pre-release labels."""
    if a == b:
        return None
    if not a or not b:
        mark = ".".join(a or b)
        return (1 if not a else -1), f"-{mark} marks a pre-release, which comes before the release"
    for x, y in zip_longest(a, b):
        if x is None or y is None:
            return (-1 if x is None else 1), "the pre-release labels match, and the longer list is higher"
        if fold:
            x, y = x.lower(), y.lower()
        if x == y:
            continue
        dx, dy = x.isdigit(), y.isdigit()
        if dx and dy:
            if int(x) != int(y):
                return side(sign(int(x), int(y)), x, y, lambda p, q: f"pre-release number {p} is lower than {q}")
        elif dx != dy:
            return side(-1 if dx else 1, x, y, lambda p, q: f"in a pre-release, the number {p} comes before the word {q}")
        else:
            return side(sign(x, y), x, y, lambda p, q: f"pre-release label {p} comes before {q} by letter")
    return None


# npm, Go, Cargo and other users of semantic versioning ---------------------

def _semver(v, most=None):
    m = re.fullmatch(r"[vV=]*(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.-]+))?(?:\+([0-9A-Za-z.-]*))?", v, re.A)
    if not m or (most and m[1].count(".") >= most):
        raise NotAVersion(v)
    return [int(x) for x in m[1].split(".")], m[2].split(".") if m[2] else []


def semver(a, b):
    (na, la), (nb, lb) = _semver(a), _semver(b)
    return numbers(na, nb) or labels(la, lb) or (0, SAME if "+" not in a + b else "what follows + does not count")


def nuget(a, b):
    (na, la), (nb, lb) = _semver(a, 4), _semver(b, 4)
    return numbers(na, nb) or labels(la, lb, fold=True) or (0, SAME)


# Python ----------------------------------------------------------------------

PEP440 = re.compile(
    r"v?(?:(?P<epoch>\d+)!)?(?P<release>\d+(?:\.\d+)*)"
    r"(?:[-_.]?(?P<pre>alpha|beta|preview|pre|a|b|c|rc)[-_.]?(?P<pre_n>\d*))?"
    r"(?:-(?P<post_n1>\d+)|(?P<post>[-_.]?(?:post|rev|r)[-_.]?(?P<post_n2>\d*)))?"
    r"(?:(?P<dev>[-_.]?dev[-_.]?(?P<dev_n>\d*)))?"
    r"(?:\+(?P<local>[a-z0-9]+(?:[-_.][a-z0-9]+)*))?", re.A)
STAGE = {"a": 0, "alpha": 0, "b": 1, "beta": 1, "c": 2, "rc": 2, "pre": 2, "preview": 2}
STAGE_NAME = {-1: "a dev release", 0: "an alpha", 1: "a beta", 2: "a release candidate", 3: "a release"}


def _pypi(v):
    m = PEP440.fullmatch(v.strip().lower())
    if not m:
        raise NotAVersion(v)
    post = int(m["post_n1"]) if m["post_n1"] else int(m["post_n2"] or 0) if m["post"] else -1
    dev = int(m["dev_n"] or 0) if m["dev"] else float("inf")
    if m["pre"]:
        stage = (STAGE[m["pre"]], int(m["pre_n"] or 0))
    else:
        stage = (-1 if m["dev"] and post < 0 else 3, 0)
    local = [(1, int(x), "") if x.isdigit() else (0, 0, x) for x in re.split(r"[-_.]", m["local"])] if m["local"] else []
    return int(m["epoch"] or 0), [int(x) for x in m["release"].split(".")], stage, post, dev, local


def pypi(a, b):
    x, y = _pypi(a), _pypi(b)
    if x[0] != y[0]:
        return side(sign(x[0], y[0]), x[0], y[0], lambda p, q: f"epoch {p}! is lower than {q}!, and the epoch counts first")
    if r := numbers(x[1], y[1]):
        return r
    if x[2] != y[2]:
        s = sign(x[2], y[2])
        if x[2][0] == y[2][0]:
            return side(s, x[2][1], y[2][1], lambda p, q: f"pre-release number {p} is lower than {q}")
        return side(s, x[2][0], y[2][0], lambda p, q: f"{STAGE_NAME[p]} comes before {STAGE_NAME[q]}")
    if x[3] != y[3]:
        return side(sign(x[3], y[3]), x[3], y[3], lambda p, q: "a post release comes after the release" if p < 0 else f"post release {p} is lower than {q}")
    if x[4] != y[4]:
        return side(sign(x[4], y[4]), x[4], y[4], lambda p, q: "a dev release comes before the thing it leads to" if q == float("inf") else f"dev release {p} is lower than {q}")
    if x[5] != y[5]:
        return sign(x[5], y[5]), "the part after + breaks the tie, and having one is higher"
    return 0, SAME


# Maven -------------------------------------------------------------------------

MAVEN = ["alpha", "beta", "milestone", "rc", "snapshot", "", "sp"]
MAVEN_SAME = {"cr": "rc", "ga": "", "final": "", "release": ""}
MAVEN_SHORT = {"a": "alpha", "b": "beta", "m": "milestone"}


def _maven(v):
    """Tokens as (separator, value), with empty endings removed."""
    v = v.strip().lower()
    if not v or re.search(r"\s", v):
        raise NotAVersion(v)
    out, sep = [], "."
    pos = 0
    while pos <= len(v):
        m = re.compile(r"\d+|[^\d.\-_]+").match(v, pos)
        if m:
            raw, pos = m[0], m.end()
            digit_next = pos < len(v) and v[pos].isdigit()
            if raw.isdigit():
                value = int(raw)
            else:
                value = MAVEN_SHORT.get(raw, raw) if digit_next else raw
                value = MAVEN_SAME.get(value, value)
        else:
            value = 0
        out.append((sep, value))
        if pos >= len(v):
            break
        if v[pos] in ".-_":
            sep = "-" if v[pos] == "_" else v[pos]
            pos += 1
        else:
            sep = "-"
    # remove empty values at the end, before each hyphen, and before each word (as Maven's own code does)
    kept = []
    for i, tok in enumerate(out):
        if i and (tok[0] == "-" or isinstance(tok[1], str)):
            while len(kept) > 1 and kept[-1][1] in (0, ""):
                kept.pop()
        kept.append(tok)
    while len(kept) > 1 and kept[-1][1] in (0, ""):
        kept.pop()
    return kept


def _maven_rank(tok):
    sep, value = tok
    if isinstance(value, int):
        return (3 if sep == "." else 2), (value,)
    word = (MAVEN.index(value), "") if value in MAVEN else (len(MAVEN), value)
    return (0 if sep == "." else 1), word


def _maven_empty(tok):
    return (tok[0], 0) if isinstance(tok[1], int) else (tok[0], "")


def _maven_name(tok, missing):
    if missing or tok[1] == "":
        return "the plain release"
    return f"{tok[0]}{tok[1]}"


def maven(a, b):
    x, y = _maven(a), _maven(b)
    for p, q in zip_longest(x, y):
        pp, qq = p or _maven_empty(q), q or _maven_empty(p)
        rp, rq = _maven_rank(pp), _maven_rank(qq)
        if not isinstance(pp[1], int) and not isinstance(qq[1], int):
            rp, rq = rp[1], rq[1]
        s = sign(rp, rq)
        if s:
            if isinstance(pp[1], int) and isinstance(qq[1], int) and pp[0] == qq[0]:
                return side(s, pp[1], qq[1], lambda m, n: f"{m} is lower than {n}")
            return side(s, _maven_name(pp, p is None), _maven_name(qq, q is None), lambda m, n: f"in Maven's order, {m} comes before {n}")
    return 0, SAME


# Ruby --------------------------------------------------------------------------

def _ruby(v):
    v = v.strip()
    if not re.fullmatch(r"\d+(?:\.[0-9a-zA-Z]+)*(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?|\d+[0-9a-zA-Z.]*", v, re.A):
        raise NotAVersion(v)
    parts = [int(x) if x.isdigit() else x for x in re.findall(r"\d+|[a-zA-Z]+", v.replace("-", ".pre."))]
    cut = next((i for i, x in enumerate(parts) if isinstance(x, str)), len(parts))

    def trim(p):
        while p and p[-1] == 0:
            p.pop()
        return p

    return trim(parts[:cut]) + trim(parts[cut:])


def rubygems(a, b):
    for i, (x, y) in enumerate(zip_longest(_ruby(a), _ruby(b), fillvalue=0), 1):
        if x == y:
            continue
        if isinstance(x, str) != isinstance(y, str):
            return side(-1 if isinstance(x, str) else 1, x, y, lambda p, q: f"the letters '{p}' mark a pre-release, which comes before the release")
        if isinstance(x, str):
            return side(sign(x, y), x, y, lambda p, q: f"'{p}' comes before '{q}' by letter")
        return number(i, x, y)
    return 0, SAME


# PHP -----------------------------------------------------------------------------

COMPOSER = {"dev": 0, "a": 1, "alpha": 1, "b": 2, "beta": 2, "rc": 3, "": 4, "stable": 4, "p": 5, "pl": 5, "patch": 5}
COMPOSER_NAME = ["a dev version", "an alpha", "a beta", "a release candidate", "a release", "a patch release"]


def _composer(v):
    m = re.fullmatch(r"v?(\d+(?:\.\d+){0,3})(?:[._-]?(stable|beta|b|rc|alpha|a|patch|pl|p)((?:[.-]?\d+)*))?([.-]?dev)?(?:\+\S*)?",
                     v.strip().lower(), re.A)
    if not m:
        raise NotAVersion(v)
    stage = COMPOSER[m[2] or ("dev" if m[4] else "")]
    return [int(x) for x in m[1].split(".")], stage, [int(x) for x in re.findall(r"\d+", m[3] or "")], 0 if m[4] else 1


def packagist(a, b):
    x, y = _composer(a), _composer(b)
    if r := numbers(x[0], y[0]):
        return r
    if x[1] != y[1]:
        return side(sign(x[1], y[1]), x[1], y[1], lambda p, q: f"{COMPOSER_NAME[p]} comes before {COMPOSER_NAME[q]}")
    if r := numbers(x[2], y[2], pad=False):
        return r
    if x[3] != y[3]:
        return sign(x[3], y[3]), "the dev version comes first"
    return 0, SAME


# R -------------------------------------------------------------------------------

def _cran(v):
    if not re.fullmatch(r"\d+(?:[.-]\d+)*", v.strip(), re.A):
        raise NotAVersion(v)
    return [int(x) for x in re.split(r"[.-]", v.strip())]


def cran(a, b):
    return numbers(_cran(a), _cran(b), pad=False) or (0, SAME)


# Debian and Ubuntu -----------------------------------------------------------------

def _epoch(v):
    head, colon, rest = v.partition(":")
    return (int(head), rest) if colon and head.isdigit() else (0, v)


def _deb_letter(c):
    return -1 if c == "~" else 0 if c == "" else ord(c) if c.isalpha() else ord(c) + 256


def _deb_part(a, b):
    """Turn by turn: a run of other characters, then a run of digits."""
    while a or b:
        ta, tb = re.match(r"\D*", a, re.A)[0], re.match(r"\D*", b, re.A)[0]
        for x, y in zip_longest(ta, tb, fillvalue=""):
            if x != y:
                s = sign(_deb_letter(x), _deb_letter(y))
                if "~" in (x, y):
                    return s, "~ comes before everything, even the end"
                return side(s, x or "the end", y or "the end", lambda p, q: f"'{p}' comes before '{q}'".replace("'the end'", "the end"))
        a, b = a[len(ta):], b[len(tb):]
        da, db = re.match(r"\d*", a, re.A)[0], re.match(r"\d*", b, re.A)[0]
        if int(da or 0) != int(db or 0):
            return side(sign(int(da or 0), int(db or 0)), int(da or 0), int(db or 0), lambda p, q: f"{p} is lower than {q}")
        a, b = a[len(da):], b[len(db):]
    return None


def debian(a, b):
    a, b = a.strip(), b.strip()
    for v in (a, b):
        if not re.fullmatch(r"(?:\d+:)?[0-9A-Za-z.+~:-]+", v, re.A):
            raise NotAVersion(v)
    (ea, ra), (eb, rb) = _epoch(a), _epoch(b)
    if ea != eb:
        return side(sign(ea, eb), ea, eb, lambda p, q: f"epoch {p} is lower than {q}, and the epoch counts first")
    ua, _, xa = ra.rpartition("-") if "-" in ra else (ra, "", "")
    ub, _, xb = rb.rpartition("-") if "-" in rb else (rb, "", "")
    if r := _deb_part(ua, ub):
        return r
    if r := _deb_part(xa, xb):
        return r[0], "in the package revision, " + r[1]
    return 0, SAME


# Red Hat, Rocky, AlmaLinux, SUSE -------------------------------------------------------

RPM_KIND = {"~": 0, "": 1, "^": 2, "word": 3, "number": 4}


def _rpm_parts(v):
    out = []
    for m in re.finditer(r"[~^]|\d+|[A-Za-z]+", v, re.A):
        t = m[0]
        out.append((t, 0) if t in "~^" else ("number", int(t)) if t.isdigit() else ("word", t))
    return out


def _rpm_part(a, b):
    for (ka, va), (kb, vb) in zip_longest(_rpm_parts(a), _rpm_parts(b), fillvalue=("", 0)):
        if (ka, va) == (kb, vb):
            continue
        s = sign(RPM_KIND[ka], RPM_KIND[kb]) or sign(va, vb)
        if "~" in (ka, kb):
            return s, "~ comes before everything, even the end"
        if ka == kb:
            return side(s, va, vb, lambda p, q: f"{p} comes before {q}")
        if "" in (ka, kb):
            return s, "one stops earlier, and the longer version is higher"
        if "^" in (ka, kb):
            return s, "^ comes after the end and before anything else"
        return s, "a word comes before a number"
    return None


def rpm(a, b):
    a, b = a.strip(), b.strip()
    if not a or not b:
        raise NotAVersion("")
    (ea, ra), (eb, rb) = _epoch(a), _epoch(b)
    if ea != eb:
        return side(sign(ea, eb), ea, eb, lambda p, q: f"epoch {p} is lower than {q}, and the epoch counts first")
    (va, da, xa), (vb, db, xb) = ra.partition("-"), rb.partition("-")
    if r := _rpm_part(va, vb):
        return r
    if da != db:
        return (1 if da else -1), "one has no release number, and having one is higher"
    if r := _rpm_part(xa, xb):
        return r[0], "in the release, " + r[1]
    return 0, SAME


# Alpine ------------------------------------------------------------------------------------

APK = ["alpha", "beta", "pre", "rc", "", "cvs", "svn", "git", "hg", "p"]


def _apk(v):
    m = re.fullmatch(r"(\d+(?:\.\d+)*)([a-z]?)((?:_(?:alpha|beta|pre|rc|cvs|svn|git|hg|p)\d*)*)(?:~[0-9a-f]+)?(?:-r(\d+))?", v.strip(), re.A)
    if not m:
        raise NotAVersion(v)
    marks = [(APK.index(n), int(d or 0)) for n, d in re.findall(r"_([a-z]+)(\d*)", m[3])]
    return m[1].split("."), m[2], marks, int(m[4]) if m[4] else -1


def alpine(a, b):
    x, y = _apk(a), _apk(b)
    for i, (p, q) in enumerate(zip_longest(x[0], y[0]), 1):
        if p is None or q is None:
            return (-1 if p is None else 1), "one has fewer numbers, and the longer version is higher"
        if i > 1 and (p[0] == "0" or q[0] == "0"):
            if p != q:
                return side(sign(p, q), p, q, lambda m, n: f"number {i}: with a leading zero, {m} and {n} are compared digit by digit")
        elif int(p) != int(q):
            return number(i, int(p), int(q))
    if x[1] != y[1]:
        return side(sign(x[1], y[1]), x[1] or "no letter", y[1] or "no letter", lambda m, n: f"{m} comes before {n}")
    for p, q in zip_longest(x[2], y[2], fillvalue=(APK.index(""), 0)):
        if p != q:
            name = lambda t: "_" + APK[t[0]] + (str(t[1]) if t[1] else "") if APK[t[0]] else "the plain release"
            return side(sign(p, q), name(p), name(q), lambda m, n: f"{m} comes before {n}")
    if x[3] != y[3]:
        return side(sign(x[3], y[3]), x[3], y[3], lambda m, n: "one has no build number, and having one is higher" if m < 0 else f"build r{m} is lower than r{n}")
    return 0, SAME


RULES = {"semver": semver, "pypi": pypi, "maven": maven, "rubygems": rubygems, "nuget": nuget, "packagist": packagist,
         "cran": cran, "debian": debian, "rpm": rpm, "alpine": alpine}

# names used in OSV advisories, package links and daily talk
NAMES = {
    "npm": "semver", "go": "semver", "golang": "semver", "crates.io": "semver", "cargo": "semver", "hex": "semver", "pub": "semver",
    "swifturl": "semver", "github actions": "semver", "gem": "rubygems", "composer": "packagist", "python": "pypi", "r": "cran",
    "ubuntu": "debian", "deb": "debian", "red hat": "rpm", "redhat": "rpm", "rocky linux": "rpm", "almalinux": "rpm", "suse": "rpm",
    "opensuse": "rpm", "fedora": "rpm", "apk": "alpine", "chainguard": "alpine", "wolfi": "alpine",
}


def system(name):
    """The rule set for a system name such as "npm" or "Debian:12"."""
    n = name.strip().lower().partition(":")[0]
    n = NAMES.get(n, n)
    if n not in RULES:
        raise KeyError(name)
    return n


def compare(system_name, a, b):
    return RULES[system(system_name)](a, b)
