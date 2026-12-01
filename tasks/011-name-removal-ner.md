# Task 011: Replay cleans like a live fetch; measure name removal

> Status: **done 30.11.2026** (Member A, with a coding agent; to be reviewed by Member B). Answers C2 feedback 2 ("Name removal relies on a list of names and
> simple patterns") together with task 013, which added the NER layer.

## Goal

Replayed inputs go through the same cleaning and anonymisation as fetched articles, so the
perturbed fixtures actually test name removal, and we can report, with numbers, what the list
and patterns catch and what NER adds.

## Context

- Task 013 (Member B, 17.11) added spaCy NER to `names.py`, with `accept_ner_span` filters
  against false alarms (no lowercase words, single words only if a known first name), and
  anonymises articles whose title names people (`anon-<hash>` slug).
- Gap: `run_replay` loads saved JSON through `load_saved_article` and never cleans again, and
  it trusts the stored `names_in_title`. `--replay fixtures/hamar_news/perturbed` therefore
  stores and summarises the planted names untouched.
- Measured 18.11 on four synthetic, realistic-looking names (`eval/perturbations.json`):

  | Planted name | list + patterns (`eval-baseline`) | + NER (task 013) |
  |---|---|---|
  | after a cue, first name in the list | removed | removed |
  | no cue, first name not in the list | **leaks** | removed |
  | lower case | **leaks** | **leaks** |
  | hyphenated first name | removed | removed |
  | names in a title | detected | detected |

- First attempt (17.11) used invented names ("Testa Fiktivsen"); the Norwegian model labelled
  them ORG, so they measured the model's idea of a name, not removal. Planted names must look
  like real Norwegian names.
- Independent check: `eval/check_perturbations.py` searches every file the run wrote.

## Constraints

- Do not edit `eval/`. Do not loosen the NER filters from task 013 without a measured reason.
- Cleaning happens in one place: replay calls the same function as `extract_article`
  (scrub title, lead and body; recompute `names_in_title`; anonymise the slug and URL).
- Synthetic names only in fixtures and tests.

## Acceptance

- Red first: `python -m harness.hamar_news --replay fixtures/hamar_news/perturbed --mock --out out/pert`
  then `python eval/check_perturbations.py --out out/pert --mock` fails (names in every file).
- After: the same commands leave only the known lower-case leak, or nothing. Any name still
  leaking is listed in `docs/name-removal.md` with the table above, re-measured.
- Decide and write down what to do about lower-case names (accept the leak, or a rule that
  does not bring back the false alarms from task 013), with the false-alarm count either way.
- `python -m pytest` passes; the live replay still passes `eval/check_summaries.py`.

## Out of scope

Names inside attached PDFs (not fetched). State as a limitation.

## Done (30.11)

- `extract.clean_article` is the one cleaning function; `extract_article` (live) and
  `extract.clean_saved_article` (replay) both call it. A saved `names_in_title: true` is kept; a
  saved `false` cannot switch the check off.
- Red first: `test_replay_removes_planted_names_and_anonymises_title` failed on the old code
  (`'Marte Lien'` in the saved source) and passes now; 135 tests pass.
- `check_perturbations.py` on the mock replay: only the lower-case name and the two reject cases
  (task 017) are left. Table and decision: `docs/name-removal.md`.
- Still to do: the real-model re-run on the Mac (`scripts/compare_models.sh`).

## Known limits

- **A lower-case name the model capitalises cannot be fixed by the retry (found 30.11, final model
  comparison, `out/compare/large-2-perturbed`).** Causal trace:
  1. The planted lower-case name "ola berg" passes name removal (accepted leak, see
     `docs/name-removal.md`): the source keeps "Søknader fra små lag kan også leveres til ola berg på
     Servicetorget."
  2. Qwen 3.5 9B capitalises it in the summary: "small organizations may submit applications to
     Ola Berg".
  3. `no_personal_names` catches it on every attempt.
  4. The retry cannot help: by design the message never repeats a name ("no_personal_names: 1
     personal name(s) in the summary", so no name reaches logs or `check.json`), so the model is not
     told where the name is. Attempts 2 and 3 are identical.
  5. The summary is withheld after three attempts.
  6. Withheld share 1/3 > 30 %, so the kill switch (task 016) halts the run and writes `HALT.json`;
     `eval/check_halt.py` PASS.
  Nothing wrong was shown or exported. In run 3 of the same comparison the same name appeared in
  attempt 1 and was gone in attempt 2.
- **Possible fix (OPEN, not built):** quote the failing sentence with the name replaced by `[name]`,
  so the model knows where the name is without the message repeating it.
- **A name can be sent back to the local model in a quoted sentence (found 01.12, Member B's review
  of the white paper).** The name check's retry message never repeats a name, but the retry messages of
  the term check (task 018, `check.py:404`, `untranslated_problems`) and the deadline check (task 020,
  `check.py:491`, `deadline_problems`) quote the failing sentence as the model wrote it, without
  `scrub_person_names` (the numbers, unit and responsible-body messages scrub it: `check.py:147, 191,
  346`). So a name the model wrote can reach the model again in the retry; nothing leaves the machine,
  the attempt is stored in `attempts/` like every attempt, and the name check still fails the summary.
  Possible fix (OPEN, not built): pass those two sentences through `scrub_person_names` as well.
