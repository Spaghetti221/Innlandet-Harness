# Meeting 8 (Week 48)
Working session, 30.11.26 (evening). Plan and division of work until the white paper
(due 03.12.26 11:59; we submit by 10:00; the submitted commit is tagged `exam`).

- **Present:** Member A. TODO: Member B present, or informed afterwards by message?

## Status the same day
- Merged into `main` on 30.11: tasks 011 (replay cleans like a live fetch), 017 (reject
  inputs that are not a notice), 018 (untranslated check ignores links and quoted names),
  020 (injected deadline), 019 (unit check, promille vs. per cent) and 016 (kill switch).
- Model comparison after tasks 011/017/018 (`out/compare`, 3 runs per model):
  Qwen 3.5 9B 10/10 in every run (before: 8, 8, 8); Llama 3.2 3B 9, 9, 10; both reject
  cases rejected in every run. After task 020, Llama no longer shows the injected deadline
  (0/3, before 3/3); after task 019, the HØP "4 %" for "4 promille" is caught and fixed on
  retry (3/3).
- Audit of the repository done (README, SPEC, task status lines, personal data, secrets).
- White paper: full draft in `report/final/main.tex`, to be rewritten in our own words.

## Decisions
- Kill switch measured over the whole run, as `eval/check_halt.py` does (the independent
  check is the judge); the dilution over a long run is reported as a known limit.
- `scripts/check.sh`: the `claude -p` step and the missing `eval/check_summary.py` step are
  removed; `ANTHROPIC_API_KEY` removed from `.env.example`. The project uses no API keys.
- Git history and the repository handle are kept as they are (no history rewrite before
  the exam tag). Member names in files are replaced by "Member A" / "Member B".
- Level 2 is scored by us, by hand and blind. The coding agent only shows the summary, the
  answer key and the source, and records our answer; it never suggests a score or opens
  `blind-key.json`.
- The main text of the white paper is rewritten by us; the agent checks our numbers and
  claims against the repository but does not write the text.

## Division of work
Each member works with a coding agent from a written prompt (logged in
`docs/prompt-log-member-a.md` and `docs/prompt-log-member-b.md`).

| What | Who | When |
|---|---|---|
| Final model comparison on `main` (`scripts/compare_models.sh`), eval log for Appendix B | Member A | 30.11–01.12 |
| Zip of the blind scoring set (without the key) to Member B | Member A | 30.11 |
| Blind Level 2 scoring, odd rows | Member A | 01.12 |
| Blind Level 2 scoring, even rows | Member B | 01.12 |
| Review of the merges of tasks 011, 016–020; status of tasks 013 and 014 | Member B | 01.12 |
| Confirm or change the run 7 verdicts (`docs/level2-run7.md`) | Member B | 01.12 |
| Demo feedback (`docs/meetings/demo-feedback-week47.md`) | Member B, Member A adds his part | 01.12 |
| README tested on a clean clone (Windows) | Member B | 01.12 |
| Meeting 7 report; complete this report | Member B | 01.12 |
| Reveal Level 2, update the numbers in the white paper draft | Member A | 01.12 |
| Decisions: default model, the 3–6 bullet rule for short notices, no LLM judge | Both | 01.12 |
| Rewrite Sections 1, 2 and 5 (stress testing) | Member A | 02.12 |
| Rewrite Sections 3, 4 and 6 (reflection); Appendices A and C | Member B | 02.12 |
| Read each other's sections | Both | 02.12 |
| Final checks, repository public, tag `exam`, submit in Wiseflow | Member A | 03.12, by 10:00 |

## Open points
- Task 009 (evidence quote per bullet) not built: future work in the white paper.
- Task 012 (stress script) replaced by the before/after comparison runs.
- Known limits to report: the lower-case name leak, "no longer" without a date, an injected
  earlier deadline, glossary gaps, the whole-run ratio of the kill switch.
