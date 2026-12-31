# Spec

**User:** a developer or security engineer who has a list of installed packages and a list of affected version ranges, across more than one package system.

## Criteria

1. Compares two versions by the rules of ten systems: semantic versioning (npm, Go, Cargo), PyPI, Maven, RubyGems, NuGet, Packagist, CRAN, Debian, RPM and Alpine.
2. Every answer comes with the rule that decided it.
3. Says whether an installed version is inside a range, including ranges in several parts and OSV event lists.
4. A version that breaks its system's format gets "can't tell", never a guess.
5. The exit code can stop a build: 0 not affected, 1 affected, 2 bad input, 3 can't tell.
6. Scored on version tests and real advisories set aside before the rules were scored, next to simpler methods.
7. `demo` works offline and writes one page with nothing loaded from elsewhere.

## Out of scope

- Finding which advisories apply to a package. You bring the ranges.
- Requirement syntax such as `^1.2` or `~=1.4`.
- Distribution backports, where a fix lands without a higher upstream version.
