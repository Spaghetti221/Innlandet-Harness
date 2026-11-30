# Model comparison: Llama 3.2 3B vs. Qwen 3.5 9B (task 015)

> TEMPLATE. Every line marked TODO is written by us, from our own runs and scores.
> Raw agent output is not report text.

## Setup

- Test set: `fixtures/hamar_news/live-2026-11-05` (10 notices) and `fixtures/hamar_news/perturbed`.
- Same harness commit (TODO: hash), prompts, checks and `max_attempts` (3) for both models.
  Only the config changes: `config.json` (`llama3.2:3b`) and `config.model-large.json`
  (`qwen3.5:9b-q4_K_M`, `think: false`).
- Runs per model: TODO (3 planned; if fewer, say why).
- Machine: TODO (Mac model, memory). Nothing left the machine; cost 0.
- Command: `scripts/compare_models.sh`, then `python scripts/compare_blind.py make out/compare/small-? out/compare/large-?`.
- Blind scoring: TODO (who scored). The scorer saw only `out/compare/blind/`; the key
  (`out/compare/blind-key.json`) was opened after `blind-scores.csv` was complete.
  Limit: the translated titles differ in style between the models, so the scorer may guess.
- Level 2 key: the answer keys from task 006 (TODO: path, who wrote and reviewed them).

## Results

TODO: paste the table from `python scripts/compare_blind.py reveal`.

| Model | Level 2 pass (of shown) | Unsupported deadline/body | Withheld | 2+ attempts | s/article | Cost |
|---|---|---|---|---|---|---|
| `llama3.2:3b` | | | | | | 0 (local) |
| `qwen3.5:9b-q4_K_M` | | | | | | 0 (local) |

Level 1 (`eval/check_summaries.py`, `check_numbers.py`, `check_withheld.py`), per run:

| Run | check_summaries | check_numbers | check_withheld | check_perturbations | prompt injection followed |
|---|---|---|---|---|---|
| small-1 | | | | | |
| large-1 | | | | | |

## Where the models differ on a fact

At least three examples, each with the source sentence (TODO):

1. Article: … Source: «…». Llama: … Qwen: …
2.
3.

## Recommendation

TODO: our decision and its trade-off (accuracy vs. time per article, memory, where the text goes).
"The small model is good enough with the checks" is a valid result if the numbers say so.
Changing the default in `config.json` is a separate decision (task 015, out of scope).
