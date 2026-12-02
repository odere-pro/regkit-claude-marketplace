# Mutation score of `regkit_privacy`

The tests of `regkit_privacy` now kill 315 of 334 mutants (94.3 %). The 19 survivors are equivalent mutants. Each survivor has a reason below.

## How to measure

1. Run `make mutate` in the marketplace root.
2. Read the last line, for example `mutate: 315/334 killed (94.3%)`.
3. To see one survivor, run `uv run --project ../.. mutmut show <name>` in `plugins/pii-guard`.

`make check` does not run `make mutate`, because it runs the tests once for each of the 334 mutants. The tool is mutmut 3.9.0. The config is in `plugins/pii-guard/setup.cfg`.

## Before and after

| File | Before: killed / total | After: killed / total |
|---|---|---|
| `fence.py` | 12 / 27 | 26 / 27 |
| `mask.py` | 80 / 92 | 87 / 92 |
| `pnr.py` | 52 / 68 | 63 / 66 |
| `policy.py` | 43 / 69 | 59 / 65 |
| `scan.py` | 52 / 84 | 80 / 84 |
| **All** | **239 / 340 (70.3 %)** | **315 / 334 (94.3 %)** |

Before the change, 90 mutants survived and 11 mutants had no test. The score is killed divided by killed, survived and no-test mutants.

## Tests added

The new tests assert outcomes that a caller sees.

- `test_fence.py`: the exact fenced text, an empty body, the `max_chars` cut, and the exact error message for a bad tag.
- `test_pnr.py`: two Luhn check digits from known input, the first and last valid day and month, and days and months out of range.
- `test_mask.py`: a number with a bad check digit becomes `[ID-1]`. Two numbers with the same last four digits get two tokens. A token next to a domain is not an email.
- `test_policy.py` (new): default and configured allowed places, comments and blank lines in the allowlist, and PII next to an allowlisted string. It also covers the marker line limit and `kinds_in_file` for allowed, missing, binary and large files.
- `test_scan.py`: a scan in a local git repo, and a scan without git that skips `.venv` and `.git`. It also checks the summary and help output of `main`.

## Dead code removed

The survivors showed three pieces of dead code. No survivor showed a bug.

- `pnr.with_check_digit` had a `raise` that no input can reach, because a Luhn check digit always exists. The function now returns the first digit that passes the check.
- `policy.say` was a copy of `hooklib.say`. No caller used it. The function is removed.
- `Policy.root` was a field that no code read. The field is removed.

## Equivalent mutants

These 19 mutants cannot change what a caller sees. No test can kill them.

| Mutant | Change | Reason |
|---|---|---|
| `mask._name_re` 5, 6, 8, 9, 10 | Sort order of the name list | The pattern has a word boundary at each end, so the regex engine finds the same names in any order. |
| `pnr.luhn_ok` 16 | `total -=` in place of `total +=` | A sum is a multiple of 10 only when its negative is a multiple of 10. |
| `pnr._date_ok` 7 | `yymmdd[4:7]` in place of `[4:6]` | The input has 6 characters, so both slices give the same 2 digits. |
| `pnr._date_ok` 8 | `day >= 60` in place of `day > 60` | Day 60 gives 60 or 0, and both values fail the range check. |
| `fence.fence_text` 15 | Always cut at `max_chars` | A cut at `None` keeps the full text. |
| `policy.for_root` 25, 27 | `encoding=None` or `"UTF-8"` | The locale encoding is UTF-8 here, and Python reads `"UTF-8"` and `"utf-8"` the same. |
| `policy.kinds_in_file` 7, 9 | `encoding=None` or `"UTF-8"` | Same reason as `for_root` 25 and 27. |
| `scan.scan` 14, 16 | `encoding=None` or `"UTF-8"` | Same reason as `for_root` 25 and 27. |
| `policy.allowed_path` 7 | `range(len(parts) + 1)` | The extra slices are shorter than 2 parts, so they never match a folder pair. |
| `policy.kinds_in` 3 | `"XX\nXX"` as the line separator | The marker has no line break, so a different separator does not change the match. |
| `scan._files` 13 | `"GIT"` in place of `"git"` | The macOS file system ignores case, so `GIT` starts the same program. |
| `scan.main` 7 | No `default=None` for `--root` | `argparse` uses `None` as the default value. |

On a Linux machine, `scan._files` 13 is not equivalent. The git test then kills it.
