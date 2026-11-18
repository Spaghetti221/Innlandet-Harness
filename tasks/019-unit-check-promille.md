# Task 019: Check units next to numbers (promille vs per cent)

> Status: **planned**. Found in run 7 (18.11.2026), see `docs/level2-run7.md`.

## Goal

A summary that changes the unit of a number from the source, such as "4 promille" into "4%", fails
the check and gets the failure as a hint for the next attempt.

## Context

- Run 7, `handlings-og-okonomiplan-2027-2030-hop-vedtatt`: the source says property tax is
  "4 promille" and "5,7 promille"; the summary says "4%" and "5.7%", ten times too high. It passed
  all 13 checks.
- `check_numbers` (task 008) only checks numbers of two or more digits, so 4 and 5.7 were never
  compared, and it does not look at units.
- Independent check: the Level 2 list in `docs/level2-run7.md`; later the answer keys (task 006).

## Constraints

- Do not edit `eval/`.
- For each number in a bullet followed by a unit (`%`, `per cent`, `percent`, `promille`, `‰`,
  `per mille`, `kroner`, `NOK`, `million`, `millioner`), find the same number in the source and
  compare the unit. `promille`/`‰` in the source with `%` in the summary is a failure; so is `%` in
  the source with `‰` in the summary.
- Numbers with a unit are checked even when they have a single digit.
- The failure message names the number and both units, for example
  `unit_changed: source says "4 promille", summary says "4%"`.

## Acceptance

- Red first: a unit test with the HØP source sentence and the run 7 bullet fails to find a problem
  today.
- After: that test reports `unit_changed`; a summary that says "4 per mille" or "0.4%" passes.
- `python -m pytest` passes, and the ten saved notices still pass `eval/check_numbers.py`.
