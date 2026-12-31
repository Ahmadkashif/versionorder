# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `29 passed in 3.85s`

**Demo:** `uv run versionorder demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Ten systems' rules | `test_each_system_orders_by_its_own_rules`, `test_every_answer_is_consistent_on_odd_input` |
| 2. Gives the rule | the same tests check for a reason; demo output |
| 3. Ranges | `test_ranges_with_several_parts`, `test_one_version_two_answers`, `test_composer_counts_pre_releases_of_the_first_affected_version` |
| 4. Never guesses | `test_invalid_versions_are_never_guessed`, `test_a_clear_match_wins_over_an_unreadable_part`, `test_long_and_odd_versions_do_not_crash` |
| 5. Exit codes | `test_exit_codes` |
| 6. Scored on set-aside data | `study/half-two.json` (667 right, 0 wrong, 33 no answer of 700), `study/advisories-two.json` (19 missed of 330,040 affected) |
| 7. Offline page | `test_demo_page_is_self_contained`, page viewed at 1100 and 375 pixels wide |

**Known gaps**

- On real advisories one sensible rule agrees with the lists as often overall. The gain is in fewer missed versions.
- One Maven rule was changed after scoring. Both scores are in `study/`.
- 12 of 691 cases in Maven's newest tests differ.
- Debian and CRAN were checked on few pairs.
