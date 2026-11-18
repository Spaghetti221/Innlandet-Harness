# Task 018: The untranslated-word check skips URLs and e-mail addresses

> Status: **planned**. Found in run 7 (18.11.2026), see `docs/level2-run7.md`.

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
