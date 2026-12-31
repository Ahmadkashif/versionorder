"""Is an installed version inside an affected range?"""
import re
from functools import cmp_to_key

from .rules import RULES, NotAVersion, packagist, system

ONE = re.compile(r"(>=|<=|>|<|==|=|!=)\s*([^\s,|]+)")


class BadRange(ValueError):
    pass


def parse(text):
    """'>=1.0 <1.4 || >=2.0 <2.1' as a list of lists of (sign, version). '||' means or, a comma or space means and."""
    out = []
    for piece in text.split("||"):
        found = ONE.findall(piece)
        if not found or re.sub(r"[\s,]", "", ONE.sub("", piece)):
            raise BadRange(text)
        out.append(found)
    return out


OPS = {">=": lambda s: s >= 0, "<=": lambda s: s <= 0, ">": lambda s: s > 0, "<": lambda s: s < 0,
       "=": lambda s: s == 0, "==": lambda s: s == 0, "!=": lambda s: s != 0}
SAY = {-1: "is before", 0: "is the same as", 1: "is after"}


def check(system_name, installed, text):
    """{"affected": True, False or None, "why": [...]}. None means it cannot be told."""
    rule = RULES[system(system_name)]
    why, unclear = [], False
    for group in parse(text):
        steps, inside = [], True
        for op, limit in group:
            if limit == "0" and op == ">=":      # advisories write 0 for "from the start"
                continue
            floor = limit
            plain = rule is packagist and re.fullmatch(r"v?[\d.]+", limit)
            if plain and op == ">=":
                floor = limit + "-dev"           # Composer reads >=1.2 as >=1.2.0.0-dev
            try:
                if max(len(installed), len(limit)) > 1000:
                    raise NotAVersion("a text over 1,000 characters")
                s, reason = rule(installed, floor)
            except NotAVersion as e:
                unclear, inside = True, None
                steps = [f"'{e}' is not a valid {system(system_name)} version"]
                break
            steps.append(f"{installed} {SAY[s]} {floor}: {reason}")
            if plain and op == "<" and s < 0 <= rule(installed, limit + "-dev")[0]:
                steps.append(f"Composer itself reads <{limit} as leaving out pre-releases of {limit}; this tool keeps them in, to be safe")
            if not OPS[op](s):
                steps, inside = steps[-1:], False
                break
        if inside:
            return {"affected": True, "why": steps or ["the range covers every version"]}
        why += [s for s in steps if s not in why]
    return {"affected": None if unclear else False, "why": why}


def from_events(system_name, events):
    """Range text from an OSV range's events."""
    rule = RULES[system(system_name)]
    marks = [(v, k) for e in events for k, v in e.items() if k in ("introduced", "fixed", "last_affected")]

    def order(p, q):
        if p[0] == "0" or q[0] == "0":
            return (p[0] != "0") - (q[0] != "0")
        return rule(p[0], q[0])[0]

    out, start = [], None
    for v, k in sorted(marks, key=cmp_to_key(order)):
        if k == "introduced":
            start = start if start is not None else v
        elif start is not None:
            out.append(f">={start} {'<' if k == 'fixed' else '<='}{v}")
            start = None
    if start is not None:
        out.append(f">={start}")
    return " || ".join(out)
