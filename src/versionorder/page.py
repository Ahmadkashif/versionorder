"""The demo page: ten lines, the same six versions as stations."""
from html import escape as e

TITLE = {"semver": ("npm, Go, Cargo", "semantic versioning"), "pypi": ("Python", "PyPI"), "maven": ("Java", "Maven"), "rubygems": ("Ruby", "RubyGems"),
         "nuget": (".NET", "NuGet"), "packagist": ("PHP", "Composer"), "cran": ("R", "CRAN"), "debian": ("Debian, Ubuntu", "dpkg"),
         "rpm": ("Red Hat, Fedora", "rpm"), "alpine": ("Alpine", "apk")}
WORD = {True: "Affected", False: "Not affected", None: "Can't tell"}
CSS = """
:root{--paper:#f4f1e8;--ink:#17324d;--line:#17324d;--soft:#5b6b78;--hot:#d6401f;--rule:#d5cfbd;--yes:#a92c10;--no:#1c6b4f;--dim:#6b6350}
*,*:before,*:after{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.5 "Gill Sans","Gill Sans MT",Cabin,Calibri,"Trebuchet MS",sans-serif}
main{max-width:980px;margin:0 auto;padding:40px 24px 64px}h1{font-size:44px;line-height:1.08;margin:0 0 14px;letter-spacing:-.01em;max-width:17em}
h2{font-size:25px;margin:56px 0 6px}p{max-width:42em;margin:0 0 14px}a{color:inherit}.soft{color:var(--soft)}
code,.v{font-family:ui-monospace,Menlo,Consolas,"DejaVu Sans Mono",monospace;font-size:.86em}
.hot{color:var(--hot);font-weight:700}
.board{margin-top:26px;border-top:1px solid var(--rule)}.row{display:grid;grid-template-columns:170px 1fr;gap:18px;padding:14px 0 12px;border-bottom:1px solid var(--rule)}
.name b{display:block;line-height:1.25}.name span{font-size:14px;color:var(--soft)}
.track{display:grid;grid-template-columns:repeat(6,1fr);position:relative}
.stop{position:relative;text-align:center;padding-top:24px;line-height:1.3}
.stop:before{content:"";position:absolute;top:7px;left:0;right:0;height:4px;background:var(--line)}
.stop:first-child:before{left:50%}.stop.last:before{right:50%}.stop:first-child.last:before{display:none}
.stop:after{content:"";position:absolute;top:0;left:50%;width:18px;height:18px;margin-left:-9px;border:4px solid var(--line);border-radius:50%;background:var(--paper)}
.stop.h:after{border-color:var(--hot);background:var(--hot)}.stop .v{display:block;font-size:13px}.stop .hot{font-size:13px}
.no{grid-column:1/-1;font-size:14px;color:var(--dim);margin-top:6px}
.ends{display:flex;justify-content:space-between;font-size:14px;color:var(--soft);padding-left:188px;margin-top:8px}
.case{display:grid;grid-template-columns:130px 1fr 190px;gap:18px;padding:16px 0;border-top:1px solid var(--rule)}
.case .ans{font-weight:700}.a1{color:var(--yes)}.a0{color:var(--no)}.a2{color:var(--dim)}.case p{margin:2px 0 0;font-size:15px}.quick{font-size:15px;color:var(--soft)}
.case .v{overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;margin:14px 0 10px}th,td{text-align:right;padding:8px 6px;border-bottom:1px solid var(--rule);font-variant-numeric:tabular-nums}
th:first-child,td:first-child{text-align:left}th{font-size:14px;font-weight:600;color:var(--soft);vertical-align:bottom}tr.me td{font-weight:700}
@media(max-width:640px){main{padding:26px 16px 48px}h1{font-size:32px}h2{font-size:22px;margin-top:42px}.row{grid-template-columns:1fr;gap:8px}.stop .v,.stop .hot{font-size:11px}
.ends{padding-left:0}.case{grid-template-columns:1fr;gap:4px}th,td{padding:7px 4px;font-size:15px}th{font-size:13px}}
"""


def line(name, groups, bad):
    stops = ""
    for i, g in enumerate(groups):
        cls = "stop" + (" last" if i == len(groups) - 1 else "") + (" h" if "1.0-1" in g else "")
        stops += f'<div class="{cls}">' + "".join(f'<span class="v{" hot" if v == "1.0-1" else ""}">{e(v)}</span>' for v in g) + "</div>"
    no = f'<div class="no">Not a valid version here: {", ".join(f"<code>{e(v)}</code>" for v in bad)}</div>' if bad else ""
    a, b = TITLE[name]
    return f'<div class="row"><div class="name"><b>{a}</b><span>{b}</span></div><div class="track">{stops}{no}</div></div>'


def case(r, quick):
    kind = {True: "a1", False: "a0", None: "a2"}[r["affected"]]
    said = {True: "affected", False: "not affected", None: "nothing, it stops with an error"}[quick]
    return (f'<div class="case"><div class="ans {kind}">{WORD[r["affected"]]}</div><div><b>{e(r["package"])}</b> <span class="v">{e(r["installed"])}</span>'
            f'<p class="soft">{e(r["system"])}, affected range <span class="v">{e(r["range"])}</span>, <a href="https://github.com/advisories/{e(r["advisory"])}">{e(r["advisory"])}</a></p>'
            f'<p>{"<br>".join(e(w) for w in r["why"])}</p></div><div class="quick">The number split says: {said}</div></div>')


def write(path, board, rows, quick, scores):
    t, adv = scores["tests"], scores["advisories"]
    names = [("versionorder", "versionorder"), ("one rule for all", "One sensible rule for every system"), ("packaging for all", "Python's rule for every system"),
             ("number split", "Split into numbers and words")]
    table = "".join(f'<tr{" class=me" if k == "versionorder" else ""}><td>{label}</td><td>{t["total"][k]["right"]}</td><td>{t["lines"] - t["total"][k]["right"] - t["total"][k]["declined"]}</td>'
                    f'<td>{t["total"][k]["declined"]}</td><td>{adv[k]["missed"]:,}</td><td>{adv[k]["declined"]:,}</td></tr>' for k, label in names)
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>versionorder</title><style>{CSS}</style></head><body><main>
<h1>Is <span class="hot">1.0-1</span> before or after 1.0?</h1>
<p>It depends on who is asking. In npm it is a test version that comes first. In Python, Java and Debian it is a later fix. Get this wrong and a security check clears a version that is affected. versionorder follows each system's own rules and says which rule decided.</p>
<div class="board">{"".join(line(*b) for b in board)}</div>
<div class="ends"><span>lowest</span><span>highest</span></div>
<p class="soft" style="margin-top:14px">The same six versions in ten systems. Versions at one stop count as equal.</p>
<h2>Ten checks against real advisories</h2>
<p>The packages, ranges and advisories are real. The list of installed versions is made up for this page, and most were picked to be hard for the shortcut many scripts use: split into numbers and words, then compare.</p>
{"".join(case(r, q) for r, q in zip(rows, quick))}
<h2>How often it is right</h2>
<p>First, {t["lines"]} pairs from Google's own version tests that were set aside while the rules were written. Then {adv["all"]["checks"]:,} checks of real versions against {adv["all"]["ranges"]:,} advisory ranges in five systems, where a miss is a version the advisory lists as affected and the method clears.</p>
<table><thead><tr><th>Method</th><th>Right</th><th>Wrong</th><th>No answer</th><th>Missed in advisories</th><th>No answer in advisories</th></tr></thead><tbody>{table}</tbody></table>
<p class="soft">versionorder gives no answer when a version breaks its system's format. It also calls {adv["versionorder"]["false alarm"]:,} versions affected that the advisories do not list. In {adv["all"]["every method says affected, list says no"]} of those cases every method that answers agrees, so the list is probably out of date. Most of the rest are PHP pre-releases, where it follows Composer's reading.</p>
<p class="soft">Advisories: GitHub Advisory Database, CC BY 4.0, served by OSV. Version tests: google/osv-scalibr, Apache 2.0.</p>
</main></body></html>
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html)
