# Task 018: The untranslated-word check skips URLs and e-mail addresses

> Status: **done 30.11.2026** (Member A, with a coding agent; to be reviewed by Member B).
> Found in run 7 (18.11.2026), see `docs/level2-run7.md`; widened 30.11 after the model comparison.

## Goal

A Norwegian word inside a URL or an e-mail address does not count as untranslated, so a good
summary is not withheld because it links to the source.

## Context

- Run 7 withheld `ny-sentrumsplan-er-vedtatt` after 3 attempts. In attempt 3 the text already says
  "city centre plan"; the only "sentrumsplan" left is in `www.hamar.kommune.no/sentrumsplan`.
  The facts in that summary match the source. It was withheld by mistake.
- The untranslated check is in `harness/hamar_news/check.py` and uses the glossary from task 007.
- Independent check: `eval/check_summaries.py` (Level 1) and the Level 2 list in
  `docs/level2-run7.md`.

## Constraints

- Do not edit `eval/`.
- Remove URLs (`http://`, `https://`, `www.` and bare domains such as `arealplaner.no`) and e-mail
  addresses from the text before the untranslated check looks for glossary terms. Nothing else
  changes: a glossary term in normal text still fails.
- The summary text itself is not changed; only what the check reads.

## Acceptance

- Red first: a unit test with a bullet that contains `www.hamar.kommune.no/sentrumsplan` and no
  other Norwegian term fails the untranslated check today.
- After: that test passes, and a test with "sentrumsplan" in normal text still fails.
- Replay of `fixtures/hamar_news/live-2026-11-05` with the real model: `ny-sentrumsplan-er-vedtatt`
  is no longer withheld only because of the URL (record the result in the PR).
- `python -m pytest` passes.

## Widened 30.11 (model comparison, task 015)

Reading Qwen 3.5 9B's attempts in `out/compare/large-*` showed that both summaries it lost in
every run were correct and withheld by this check, not by the model:

- `ny-sentrumsplan-er-vedtatt`: from attempt 2 the only "sentrumsplan" left was in
  `www.hamar.kommune.no/sentrumsplan` (the case this task was written for).
- `tilskudd-til-inkludering-av-barn-og-unge-2027`: "The grant scheme "tilskudd til inkludering av
  barn og unge" …" — the official name in quotes, next to the English term.

Qwen varies little between attempts, so a false alarm on attempt 1 repeats on 2 and 3; Llama's
rewording sometimes avoided it by chance.

Done:
- The check reads the text without brackets (as before), links, e-mail addresses and quotes
  (`"…"`, `«…»`, `“…”`). A quote that does not close on its line is not removed.
- The failure message quotes the sentence the term is in, so the model knows where to change it
  (same idea as task 005).
- Red first: three new tests in `tests/test_check.py` failed before the change; 137 tests pass after.
- Re-checked offline on the stored attempts in `out/compare/`: the two correct Qwen summaries now
  pass; the remaining failures are real Norwegian left in prose ("via Bufdirs søknadsportal for
  tilskudd", "bestemmelse", "saksnummer").

Still to do: re-run `scripts/compare_models.sh` on the Mac and record the new Level 1 and withheld
numbers here and in the white paper.

## Known limits (OPEN, not fixed)

Found 30.11 reading Llama's withheld `offentlig-ettersyn-mindre-endring-av-sentrumsplanen-1` in
`out/compare/small-1` and `small-2` (all six failing attempts were the model's error, not this check's):

- **Glossary gaps.** "Bevaringshensyn på eiendommen Briskebyvegen 8d" and "innskrenket sone med krav
  til aktive 1. etasjer" are Norwegian left in English prose, but neither term is in the glossary,
  so the check does not see them. It only fails the summary because of "bestemmelse".
- **Truncated feedback quote.** The sentence quoted back to the model is cut at "1. etasjer", which
  is read as a sentence end, so the model is shown "etasjer, and an endret bestemmelse § 4.4.4 …".
  The term is still in the quote; whether a full quote would help Llama is untested.
- **Fact error the checks do not see (Level 2).** `small-2` says the case documents "can be accessed
  at the municipal council meeting"; the source only says "Se saksdokumenter og protokoll (sak
  37/2026), kommunestyremøte" (see the documents and minutes of the council meeting).
