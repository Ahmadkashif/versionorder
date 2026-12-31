# versionorder

Version `1.0-1` comes before `1.0` in npm and after it in Python, Java and Debian. A security check that uses one rule for all of them can clear a version that is affected, so versionorder uses each package system's own rules and tells you which rule decided.

![The demo page: the same six versions in order in ten package systems](demo/screenshot.png)

## Quick start

```sh
uv run versionorder demo
uv run versionorder check npm 1.0.0-1 "<1.0.0"
uv run versionorder check PyPI 2.9.23 ">=2.9 <2.9.23rc1 || >=2.10 <2.10.12"
uv run versionorder compare debian 1.0~rc1-1 1.0-1
uv run versionorder sort maven 1.0-sp 1.0 1.0-rc1 1.0-1
uv run versionorder list installed.csv
```

`list` reads a CSV with `system`, `installed` and `affected` columns, plus any others you like. The exit code is 1 if anything is affected, 3 if something cannot be told, 0 if all is clear and 2 for bad input.

Names from OSV advisories work too, such as `crates.io`, `Debian:12` and `Rocky Linux`. No packages are needed beyond Python 3.12.

## How it works

There is one short function per system in `src/versionorder/rules.py`, written from that system's published rules (`uv run versionorder systems` lists them). Each returns the order and the reason. No model is used.

A version its system would refuse, such as `0.1-bulbasaur` on PyPI, gets "can't tell". Short versions such as `1.0` are accepted under semantic versioning and read as `1.0.0`.

## Results

**Version tests.** Google's OSV-Scalibr project publishes version pairs with the right order. I split them in two by a hash before writing the rules, and scored the second half once. It has 700 pairs.

| Method | Right | Wrong | No answer |
|---|---|---|---|
| versionorder | 667 | 0 | 33 |
| One sensible rule for every system | 627 | 73 | 0 |
| Split into numbers and words | 579 | 70 | 51 |
| Python's rule (`packaging`) for every system | 511 | 14 | 175 |

The 33 without an answer are not valid in their system. On the 667 others, the one sensible rule gets 602. More than half the pairs are Alpine's; without them it is 293 of 293 for versionorder and 231 for the one rule.

**Real advisories.** GitHub's advisories give a range and also list the affected versions one by one. I took every version listed for a package and tried it against each of that package's ranges, on the half of packages set aside: 805,809 checks over 22,549 ranges.

| Method | Affected versions missed | Called affected, not listed | No answer |
|---|---|---|---|
| versionorder | 19 | 1,233 | 294 |
| Python's rule for every system | 110 | 650 | 99,167 |
| One sensible rule for every system | 263 | 694 | 0 |
| Split into numbers and words | 938 | 2,270 | 89,160 |

- Real versions are mostly easy. The one sensible rule agrees with the lists slightly more often overall (804,852 checks against 804,263).
- The gain is in misses, the costly kind of mistake: 19 against 263.
- 12 of the 19 misses are one Ruby package (`openc3`), whose list includes versions well above the stated fix. The other six in Java are `esapi` versions such as `2.0_rc11`, and the last is a PHP build tag.
- Of the 1,233, every method that answers agrees on 674, so those lists are probably out of date. Most of the rest are PHP pre-releases. Composer reads `>=3.11` as including `3.11.0-rc2`, and so does this tool.

**What changed after scoring.** One Maven rule: zeros before a word are now dropped, so `1.0.rc1` equals `1.0-rc1`. Maven's own code does this and its web page does not say it. The version test scores stayed the same. On the advisories, "called affected, not listed" went from 1,226 to 1,233 and misses stayed at 19. First scores are in `study/`.

I had seen simpler methods' totals on all of Google's pairs before splitting them, but not the pairs in the second half.

## Limits

- You bring the ranges. It does not look up advisories.
- For PHP, Composer reads `<1.3` as leaving out 1.3's release candidates. This tool counts them as affected and says so.
- Maven has published more than one version of its rules. Of 691 cases in its newest test file, 679 match. The rest are shapes such as `1-0-1` and `1-ga1`.
- Linux distributions often fix a package without moving to a higher upstream version. Use the distribution's own ranges for those.
- The real-advisory check covers five systems. Debian, RPM, Alpine, CRAN and semantic versioning were checked on Google's pairs only, and CRAN and Debian have few of them.
- Google's [osv-scalibr](https://github.com/google/osv-scalibr) does version comparison for Go programs. This is a small Python tool that also explains its answers.

## Run the study again

```sh
mkdir -p data/osv
B=https://raw.githubusercontent.com/google/osv-scalibr/main/semantic/testdata
for s in debian redhat alpine maven pypi rubygems packagist cran semver nuget; do curl -sS -o data/ver_$s-versions.txt $B/$s-versions.txt; done
for s in PyPI Maven RubyGems NuGet Packagist; do curl -sS -o data/osv/$s.zip https://osv-vulnerabilities.storage.googleapis.com/$s/all.zip; done
python3 scripts/prepare.py
uv run --group study python scripts/study.py two
uv run --group study python scripts/advisories.py two
```

Both sources change over time, so new downloads will give slightly different counts.

## Data and licence

See [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.
