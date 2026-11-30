# Task 019: Check units next to numbers (promille vs per cent)

> Status: **done 30.11.2026** (Member A, with a coding agent; to be reviewed by Member B).
> Found in run 7 (18.11.2026), see `docs/level2-run7.md`. Branch `task/019-unit-check`, built on
> `task/020-injected-deadline` (both add a call on the same line of `validate_summary`).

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
- **Not only run 7.** In the model comparison (task 015), Llama 3.2 3B's shown, Level-1-passing HØP
  summary said "4%" and "5.7%" in **3 of 3** runs after tasks 011/017/018 (`out/compare/small-1..3`)
  and in **2 of 3** before them (`out/compare-before-fixes/small-1`, `small-3`). Qwen 3.5 9B wrote
  "4 promille" or "4 per mille" in 3 of 3. This is a Level 2 error (a fact ten times wrong) that
  code can now see.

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

## Measured before building

A prototype of the rule below, run on every stored real run (`out/run2`–`run7`, `eval2`, `eval008`,
`compare`, `compare-before-fixes`, `inj020-1..3`, `archive`: 237 summary files, 369 attempt files),
on the model's own text only (the Summary section, or the "Model answer" of an attempt):
**50 flags (14 in summaries, 36 in attempts), all of them HØP's "4%"/"5.7%" against "4"/"5,7
promille"; 0 false alarms.** Shown summaries flagged: `run6`, `run7`, `compare-before-fixes/small-1`,
`small-3`, `compare/small-1`, `small-2`, `small-3`. The implemented check gives the same numbers.

## Done (30.11)

- `check.unit_problems(summary, source_text)`, called from `validate_summary` (also in mock mode).
  A number directly followed by a unit gets a unit class: per cent (`%`, `per cent`, `percent`,
  `prosent`), per mille (`promille`, `‰`, `per mille`, `per thousand`), kroner (`kroner`, `kr`,
  `NOK`), million (`million`, `millioner`, `mill.`), billion (`milliard`, `milliarder`, `billion`,
  `mrd.`). If the source gives the same number a unit, and none of its units is in the same class,
  it fails: `unit_changed: source says "4 promille", summary says "4%", in: "<sentence>"`.
- The units beyond the list above (`milliard`/`billion`, `per thousand`, `mill.`, `mrd.`) only make
  the check stricter; they are included in the measurement (0 false alarms). Our decision, 30.11.
- Same number: "5,7" = "5.7"; groups of exactly three digits after a space, comma or point are
  thousands ("260 000" = "260,000" = "260000"). A number the source writes without a unit is not
  compared. Single digits are checked.
- Red first: four tests failed before the change (`validate_summary` found nothing wrong with the
  run 7 bullet). A fifth test, for thousands, was added after the agent found its own bug in review:
  "260,000" was read as the decimal 260.000, so it was never compared (the test passed for the wrong
  reason). 150 tests pass.
- Acceptance: the stored `out/run7` HØP summary fails with both `unit_changed` messages. Mock:
  perturbed (only `ola berg`), live 10/10, `check_numbers` PASS, `--mock-bad` 10 withheld.

### Real Llama 3.2 3B, live replay, 3 runs (`out/llama019-1..3`)

| Run | HØP attempt 1 | HØP shown summary | Level 1 | withheld | check_numbers |
|---|---|---|---|---|---|
| 1 | "4%", "5.7%" (also 10 bullets, "startlån") | "4 promille", "5.7 promille" (attempt 2) | 9/10 | 1 (sentrumsplanen-1) | PASS |
| 2 | "4%", "5.7%" (caught: `unit_changed`) | "4 promille", "5.7 promille" (attempt 2) | 10/10 | 0 | PASS |
| 3 | "4%", "5.7%" (caught: `unit_changed`) | "4 promille", "5.7 promille" (attempt 2) | 10/10 | 0 | PASS |

HØP: **0/3 withheld, 3/3 fixed on retry**; before this task the shown summary said "4%" in 3/3. Llama
still writes "4%" first every time; the check is what fixes it. The unit is now the Norwegian word
"promille" in an English summary (as Qwen also writes); the untranslated check does not flag it
(not in the glossary), and it is no longer wrong by a factor of ten.

## Known limits

- A unit before the number ("NOK 450 million") is read only from the unit after it ("million").
- "1,200" is read as one thousand two hundred, not 1.2 (Norwegian decimal comma); none in the
  stored runs.
- A number that is right but attached to the wrong thing is still task 009.
- **OPEN: "promille" shown in English summaries.** After the retry, Llama's HØP summary says
  "4 promille" in 3/3 runs (`out/llama019-1..3`), as Qwen does. It is right, not ten times wrong,
  but it is a Norwegian word in an English summary; the untranslated check does not flag it (not in
  the glossary). Left as it is, 30.11 (our decision).
