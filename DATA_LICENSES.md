# Data licences

The MIT licence in this repo covers the code only.

## Version tests from google/osv-scalibr

- https://github.com/google/osv-scalibr, folder `semantic/testdata`, ten files.
- Licence: "Apache License, Version 2.0", from https://raw.githubusercontent.com/google/osv-scalibr/main/LICENSE (read 2026-12-31).
- Fetched 2026-12-31 with curl from raw.githubusercontent.com.
- In this repo: scores, plus the few pairs in `study/` that a method declined or got wrong. Those pairs stay under Apache 2.0, with the full text in `study/LICENSE-APACHE-2.0`.

## GitHub Advisory Database, served by OSV

- https://github.com/github/advisory-database, fetched 2026-12-31 as `all.zip` files for PyPI, Maven, RubyGems, NuGet and Packagist from https://osv-vulnerabilities.storage.googleapis.com.
- Licence: "CC-BY 4.0", from OSV's data page https://google.github.io/osv.dev/data/ (read 2026-12-31). Full text: https://creativecommons.org/licenses/by/4.0/.
- Only records with a GHSA id were used.
- In this repo: package name, version, range and id from ten advisories, in `src/versionorder/example/installed.csv`, shortened from the originals. Copyright GitHub, Inc. and contributors.

## Maven's own tests

- `ComparableVersionTest.java` from https://github.com/apache/maven, Apache License 2.0, fetched 2026-12-31. Used by `scripts/maven_own_tests.py`. Not in this repo.
