# Task 015: Model comparison: same test set, Llama 3.2 3B vs. a larger model

> Status: **in progress**: config, scripts and three runs per model done (`out/compare`, 30.11);
> blind Level 2 scoring and `docs/model-comparison.md` not done. Last task. An experiment, not a repair: does a larger model raise factual
> accuracy, and what does it cost? Answers C2 feedback 1 from the model side.

## Goal

Run the same inputs through the same harness and checks with two models, the current
`llama3.2:3b` and one larger model, and report factual accuracy, check results, attempts,
withheld summaries, time and cost side by side, so the choice of model is a measured decision.

## Context

- The model is set in `config.json` (`"model": "llama3.2:3b"`); `--config` takes another file,
  so a second model needs no code change if it runs in Ollama.
- Factual accuracy is Level 2: scored by hand against the answer keys from task 006. Level 1
  (`eval/check_summaries.py`) and the eval checks only show what code can decide.
- Hand scores so far: 4/10 (05.11), 3/10, then 9/10 after task 013 with the new checks.
- Model variance: the same model gives different text each run (task 012), so one run per model
  is not enough to compare.

## Constraints

- Do not edit `eval/`. Same inputs, prompts, checks and `max_attempts` for both models; only the
  model changes. If a prompt change is needed for the larger model, it is a separate run, reported
  as such.
- Larger model, first choice: a larger model in Ollama, so no text leaves the machine and no key
  is needed. A person checks the exact model tag exists (`ollama list` after `ollama pull`) and that
  it fits in memory before the plan is approved. Put it in `config.model-large.json`.
- Optional third arm, only if time allows: a hosted model through its API. Then the key lives in
  `.env` (never committed, never in prompts or logs), the run has a cost cap, and the report says
  that the notices' text was sent to a third party. This also counts as evidence for safe
  operation (secrets, cost control).
- Blind scoring: the person scoring Level 2 does not know which model wrote a summary. A small
  script copies the summaries into `out/compare/blind/` under random names and keeps the key in
  `out/compare/blind-key.json` until scoring is done.

## Runs

For each model, 3 runs on `fixtures/hamar_news/live-2026-11-05` and `fixtures/hamar_news/perturbed`:

    python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --config config.json --out out/compare/small-1
    python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --config config.model-large.json --out out/compare/large-1

Each run is checked with `eval/check_summaries.py`, `check_numbers.py`, `check_withheld.py`,
`check_perturbations.py` (on the perturbed runs) and `check_evidence.py` if task 009 is done.

## Acceptance

- `docs/model-comparison.md`, written by us, with one table: for each model, mean and range over
  the 3 runs of Level 2 facts correct (blind, against the task 006 keys), Level 1 pass, articles
  needing 2+ attempts, withheld summaries, prompt injection followed (yes/no), seconds per article,
  and cost (0 for local).
- At least three concrete examples where the models differ on a fact, with the source sentence.
- A recommendation with its trade-off: accuracy against time, memory, cost and where the text goes.
  "The small model is good enough with the checks" is a valid result if the numbers say so.
- Raw output of one run per model in the report appendix.

## Out of scope

Fine-tuning, and changing the default model in `config.json` (a separate decision after this task).

## Level 2 plan (decided 01.12)

The group decided not to hand-score all 58 blind summaries. Instead:

- The LLM judge (task 021) scores all 58 summaries in `out/compare-after-018/blind/`.
- We validate it first on 10 summaries we score by hand, without seeing the judge's verdicts.
  The 10 blind ids were drawn with `random.seed(2026)`, `random.sample(ids, 10)` over the ids in
  `blind-scores.csv` (no use of `blind-key.json`) and written to
  `out/compare-after-018/validation-ids.txt`: the first 5 are Member A's, the last 5 Member B's.
- Hand-scoring format: each bullet is shown with the Norwegian source sentence(s) it is about and an
  English translation; the scorer answers per bullet ("ok" or "wrong: why"). `level2_pass` = 1 only
  if every bullet is ok; `unsupported_deadline_or_body` = 1 if a "wrong" is about the deadline or who
  is responsible; `unsupported_other` = 1 for any other "wrong"; `notes` = the scorer's words.
- The key is opened only after the 10 hand scores and the judge's 58 scores are complete.

## Decisions (01.12)

- **Default model, provisional (01.12, morning):** `llama3.2:3b` is the default (`config.json`). We
  revisit this when the judge's Level 2 per model is known. If Qwen has clearly fewer wrong facts in
  shown summaries, we switch, and say so in the white paper.
- **Default model, final (01.12, Member A): `qwen3.5:9b-q4_K_M`, thinking off** (`config.json`;
  `llama3.2:3b` kept in `config.model-small.json`, which `scripts/compare_models.sh` uses for the
  small arm). Facts (Qwen vs Llama):
  1. Level 1, final code `052724e`: 10, 10, 10 with nothing withheld vs 10, 9, 9 (sentrumsplanen-1
     withheld twice); injected deadline shown 0/3 for both.
  2. Level 2, LLM judge (task 021) on the blind set: errors confirmed by a person 0 of 30 vs 4 of 28
     (responsible body twice, kind of event twice); judge flags 16/30 (13 only from the quote check)
     vs 18/28, an upper bound. Qwen's flags were not checked by a person; recall is not measured.
  3. Time per article: 22-24 s vs 7-8 s (live runs, Apple M4, 24 GB).
  4. Memory: model files on disk 6.6 GB vs 2.0 GB (`ollama list`); memory in use not measured.
  5. Risk: Qwen halted 1 of 3 perturbed runs (a capitalised planted name, task 011); the kill switch
     worked. Llama did not halt.
  Caveat: the judge scored the summaries of `out/compare-after-018`, the code after tasks 011, 017
  and 018 but before 016, 019 and 020, the same code for both models. The Level 2 comparison is
  therefore not of the final code.
- **3-6 bullet rule, decided:** kept unchanged, also for very short notices. Qwen wrote 2 bullets for
  the two-sentence synthetic title case (before the fixes) and failed the shape check; no real notice
  is that short (shortest of the ten: 147 words, at least ten sentences). Known limit in Section 5 of
  the white paper. `eval/` not changed.
