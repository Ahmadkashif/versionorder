import json
import random
import re

import pytest

from versionorder import affected, cli
from versionorder.rules import NAMES, RULES, SOURCES, NotAVersion, compare

# Cases written from each system's published rules, not copied from Google's files.
ORDERS = {
    "semver": "1.0.0-1 < 1.0.0-2 < 1.0.0-10 < 1.0.0-alpha < 1.0.0-alpha.1 < 1.0.0-rc.1 < 1.0.0 = 1.0.0+build9 < 1.0.1",
    "pypi": "1.0.dev1 < 1.0a1.dev2 < 1.0a1 < 1.0b2 < 1.0rc1 = 1.0-c1 < 1.0 = 1.0.0 < 1.0+local < 1.0.post1.dev3 < 1.0.post1 = 1.0-1 < 1.1 < 1!0.1",
    "maven": "1-alpha1 = 1-a1 < 1-beta < 1-m2 < 1-rc = 1-cr < 1-SNAPSHOT < 1 = 1.0 = 1-ga = 1.final < 1-sp < 1-foo2 < 1-foo10 < 1-1 < 1.1",
    "rubygems": "1.0.a9 < 1.0.a.10 < 1.0.b1 < 1.0 = 1 < 1.0.1 < 1.2 < 1.10",
    "nuget": "1.0.0-alpha < 1.0.0-BETA = 1.0.0-beta < 1.0.0-beta2 < 1.0.0 = 1.0.0.0 < 1.0.0.1",
    "packagist": "1.0-dev < 1.0-alpha1 = 1.0a1 < 1.0-beta2 < 1.0-RC1 < 1.0 = v1.0.0 < 1.0-patch1 < 1.0.1",
    "cran": "1.0 < 1.0.0 < 1.0-1 = 1.0.1 < 1.0-10",
    "debian": "1.0~rc1-1 < 1.0-1~deb12u1 < 1.0-1 < 1.0-1+b1 < 1.0-2 < 1.0+dfsg-1 < 1.0.1-1 < 1:0.5-1",
    "rpm": "1.0~rc1-1 < 1.0-1 < 1.0-1.el9 < 1.0-2.el9 < 1.0-10.el9 < 1.0^git1-1 < 1.0.1-1 < 1:0.1-1",
    "alpine": "1.0_alpha < 1.0_rc1 < 1.0 < 1.0-r1 < 1.0-r10 < 1.0_git20200101 < 1.0_p1 < 1.0a < 1.0.1",
}


@pytest.mark.parametrize("name", RULES)
def test_each_system_orders_by_its_own_rules(name):
    parts = ORDERS[name].split()
    versions, groups, n = parts[::2], [], 0
    for i, v in enumerate(versions):
        n += i > 0 and parts[2 * i - 1] == "<"
        groups.append(n)
    for i, a in enumerate(versions):
        for j, b in enumerate(versions):
            want = (groups[i] > groups[j]) - (groups[i] < groups[j])
            got, why = compare(name, a, b)
            assert got == want, (a, b)
            assert why


def test_every_answer_is_consistent_on_odd_input():
    """Swapping the two sides flips the answer, and order carries over a chain, for made-up versions."""
    rng = random.Random(3)
    bits = ["0", "1", "2", "10", "01", ".", ".", "-", "_", "~", "+", "a", "rc", "beta", "dev", "p", "sp", "ga", "r", "x", "^", ":"]
    for name, rule in RULES.items():
        pool = []
        while len(pool) < 45:
            v = "1" + "".join(rng.choice(bits) for _ in range(rng.randint(0, 6)))
            try:
                assert rule(v, v)[0] == 0
                pool.append(v)
            except NotAVersion:
                pass
        for a in pool:
            for b in pool:
                assert rule(a, b)[0] == -rule(b, a)[0], (name, a, b)
        if name == "maven":     # Maven's published rules are not a perfect order for odd strings
            continue
        for a in pool:
            for b in pool:
                if rule(a, b)[0] <= 0:
                    for c in pool:
                        if rule(b, c)[0] <= 0:
                            assert rule(a, c)[0] <= 0, (name, a, b, c)


def test_one_version_two_answers():
    assert affected.check("npm", "1.0.0-1", "<1.0.0")["affected"] is True
    assert affected.check("PyPI", "1.0.0-1", "<1.0.0")["affected"] is False


def test_ranges_with_several_parts():
    r = ">=1.0 <1.4.2 || >=2.0, <2.0.3"
    for v, want in {"0.9": False, "1.0": True, "1.4.2": False, "1.9": False, "2.0.2": True, "2.0.3": False}.items():
        got = affected.check("pypi", v, r)
        assert got["affected"] is want and got["why"], v
    assert affected.check("pypi", "1.0", ">=0")["affected"] is True
    ev = [{"introduced": "2.0"}, {"fixed": "2.0.3"}, {"introduced": "0"}, {"last_affected": "1.4.1"}]
    assert affected.from_events("PyPI", ev) == ">=0 <=1.4.1 || >=2.0 <2.0.3"


@pytest.mark.parametrize("name,bad", [("pypi", "0.1-bulbasaur"), ("npm", "latest"), ("alpine", "1.0-1"), ("cran", "1.0a"),
                                      ("packagist", "dev-main"), ("debian", "1.0 beta"), ("maven", ""), ("rpm", ""), ("nuget", "1.2.3.4.5"), ("rubygems", "x")])
def test_invalid_versions_are_never_guessed(name, bad, capsys):
    assert affected.check(name, bad, "<1.0")["affected"] is None
    assert cli.main(["check", name, bad, "<1.0"]) == 3
    assert "can't tell" in capsys.readouterr().out


def test_a_clear_match_wins_over_an_unreadable_part():
    assert affected.check("pypi", "1.5", ">=foo || >=1.0 <2.0")["affected"] is True
    assert affected.check("pypi", "3.0", ">=foo || >=1.0 <2.0")["affected"] is None


def test_composer_counts_pre_releases_of_the_first_affected_version():
    assert affected.check("Packagist", "3.11.0-rc2", ">=3.11 <3.11.8")["affected"] is True
    got = affected.check("Packagist", "3.11.8-RC1", ">=3.11 <3.11.8")
    assert got["affected"] is True and "Composer itself" in got["why"][-1]


def test_exit_codes(tmp_path, capsys):
    assert cli.main(["check", "npm", "1.2.3", "<1.2.4"]) == 1
    assert cli.main(["check", "npm", "1.2.4", "<1.2.4"]) == 0
    assert cli.main(["check", "nope", "1.2.4", "<1.2.4"]) == 2
    assert cli.main(["check", "npm", "1.2.4", "~1.2"]) == 2
    assert cli.main(["compare", "npm", "1.0", "what?"]) == 3
    f = tmp_path / "a.csv"
    f.write_text("system,package,installed,affected\nnpm,x,1.0.0,<0.9\nDebian:12,y,1.0-1,<1.0-1+deb12u1\n")
    assert cli.main(["list", str(f)]) == 1
    f.write_text("package\nx\n")
    assert cli.main(["list", str(f)]) == 2
    f.write_text("system,installed,affected\nnope,1,<2\n")
    assert cli.main(["list", str(f)]) == 2
    assert "line 2" in capsys.readouterr().err
    assert cli.main(["list", str(tmp_path / "none.csv")]) == 2


def test_long_and_odd_versions_do_not_crash():
    for name in RULES:
        for v in ["9" * 400, "9" * 9000, "1." * 300 + "1", "1.0\n", "١.٢", "1.0-é", "", " ", "-", "~", "1..2", "^", ":"]:
            assert affected.check(name, v, "<2.0")["affected"] in (True, False, None)


def test_every_rule_set_names_its_source():
    assert set(SOURCES) == set(RULES) and set(NAMES.values()) <= set(RULES)


def test_demo_page_is_self_contained(tmp_path):
    out = tmp_path / "index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    html = out.read_text()
    assert not re.search(r"<script|<link|<img|url\(|@import", html)
    assert set(re.findall(r'(?:src|href)="(https?://[^/"]+)', html)) == {"https://github.com"}
    assert html.count('class="row"') == 10 and html.count('class="case"') == 10
    s = json.loads((cli.EXAMPLE / "scores.json").read_text())
    assert f"<td>{s['tests']['total']['versionorder']['right']}</td>" in html
