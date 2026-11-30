# Task 016: Kill switch: halt and block export when a run goes wrong

> Status: **done 30.11.2026** (Member A, with a coding agent; to be reviewed by Member B). Exam section 3.2 (safe operation): "a measurable condition under which
> autonomous operation is halted, and the mechanism that halts it", plus a cost budget per run.

## Goal

After every pass, the harness measures two things and halts if either crosses its limit: the
share of summaries withheld, and the number of model calls. A halted run writes `HALT.json`
with the reason, exports nothing, and the scheduled loop stops until a person removes the file.

## Context

- Today the harness stops only when the model server is unreachable or a spaCy model is missing.
  Nothing stops a run that produces bad summaries, or a model that keeps failing and retrying.
- Summaries are never published automatically: a person runs the export (human-in-the-loop gate).
  The kill switch protects that gate from a bad run.
- A withheld summary (task 010) is the harness's own signal that something failed: a name, a
  wrong date, the wrong language, an invented number (task 008). Many at once means the model,
  the prompt or the source has changed, not one bad article.
- Model calls per run: `attempts/` holds one file per call (`attempt-N.md`, `title-attempt-N.md`).
  Eval run 2: 19 summary calls for 10 articles.
- Independent check: `eval/check_halt.py` (committed before this task).

## Constraints

- Do not edit `eval/`.
- Limits in `config.json`, with these defaults:
  `"halt_withheld_ratio": 0.3` (halt if more than 30 % of the summaries in a pass are withheld),
  `"max_model_calls_per_article": 4` (halt if a pass uses more than 4 × articles model calls).
- `HALT.json` in the run root (`<out>` or `<out>/mock`):
  `{"reason": "...", "articles": N, "withheld": N, "model_calls": N, "limits": {...}, "time": "..."}`.
- With `HALT.json` present: the export refuses with a clear message and writes nothing; the loop
  (no `--once`) exits with code 3; a new pass refuses to start. Only a person deleting the file
  resumes. No automatic reset.
- The budget is also enforced during the pass: stop calling the model once the budget is used,
  and write `HALT.json` then, not only at the end.

## Acceptance

- Red first: `python eval/check_halt.py --out out/bad --mock` fails on a `--mock-bad` run
  (10/10 withheld, no `HALT.json`).
- `--mock-bad` replay: `HALT.json` with reason "withheld"; `eval/check_halt.py --out out/bad --mock`
  prints PASS; `python -m harness.hamar_news.export --run out/bad --mock` refuses.
- `--mock` replay: no `HALT.json`, `eval/check_halt.py` prints PASS, export works.
- A test with a fake model that always fails and `max_model_calls_per_article: 1` halts on the budget.
- `python -m pytest` passes.

## Out of scope

Alerts (e-mail, chat). The log line and `HALT.json` are enough for the exam.

## Decided 30.11: the whole run, exactly as `eval/check_halt.py`

The text above says "of a pass"; `eval/check_halt.py` measures the whole run root (every article
in `state.json`, every attempt file). We follow the independent check, which is the judge and
which we do not edit. For every replay before the exam, a pass is the whole run anyway.

## Measured before building

`eval/check_halt.py`, unchanged, on 27 stored real runs (`out/compare/*`, `out/compare-before-fixes/*`,
`out/llama019-1..3`, `out/inj020-1..3`, `out/run6`, `out/run7`, `out/eval2`):

- No normal run would halt: at most **2.9 model calls per article** (`run6`, `run7`: 29 calls for
  10 articles; limit 4) and at most **20 % withheld** (limit 30 %).
- `out/inj020-2` would halt: 1 of 3 perturbed articles withheld, **33 %** (the prompt-injection
  case, where Llama kept the injected deadline in all three attempts). That is the intended halt.
- Red first: `eval/check_halt.py --out out/bad-main --mock` printed FAIL (10/10 withheld, no
  `HALT.json`); the normal `--mock` run printed PASS.

## Done (30.11)

- `harness/hamar_news/killswitch.py`: the two limits computed as `eval/check_halt.py` does,
  `HALT.json` (`reason`, `articles`, `withheld`, `model_calls`, `limits`, `time`), `HaltedError`,
  exit code 3. Limits in `config.json`, `config.model-large.json` and the defaults in `config.py`.
- End of every pass (`run_once`, `run_replay`): `HALT.json` if a limit is crossed.
- During the pass: after every saved attempt (summary and title), the call count is checked
  against the budget; the pass stops when it is crossed, and the remaining inputs get no model call.
- **Why the first call past the budget is allowed.** `check_halt.py` counts attempt files on disk
  and fails a run whose `HALT.json` exists while `calls > 4 x articles` is false. If the harness
  stopped *before* the call that would cross the budget, exactly `4 x articles` files would be on
  disk, and `check_halt` would report "HALT.json exists but no limit is crossed". So the call that
  crosses it is made and saved, then the pass stops: on disk the limit is crossed, and the halt
  agrees with the check. Cost: one model call. The budget during the pass counts the articles
  already in `state.json` plus every input left in the pass (an upper bound), so a halt during the
  pass is also a halt by the end-of-run rule.
- A new pass refuses to start while `HALT.json` exists (`--once`, `--replay` and the loop: exit 3);
  the loop also stops right after the pass that wrote it, not after the next 6-hour sleep.
- `python -m harness.hamar_news.export` refuses (exit 3, nothing written) if any `--run` is halted.
- Tests (`tests/test_hamar_news.py`): five failed before the change (red); a sixth ("normal mock
  does not halt") passed before and after, as it should; a seventh (the loop stops at once) was
  added after the change and was not seen red. 157 tests pass.
- Acceptance: `--mock-bad` writes `HALT.json` ("withheld 10/10 > 30% of the articles"), exits 3,
  and a second start exits 3; `check_halt.py --mock` PASS (also with `--export`); the export refuses
  with exit 3 and writes nothing; `check_withheld.py --mock-bad-run` still PASS (the summaries are
  written as withheld before the halt). `--mock`: no `HALT.json`, `check_halt` PASS, export works.
  Budget: `--mock-bad` with `max_model_calls_per_article: 1` stops after 11 calls (budget 10),
  3 articles in state; `check_halt.py` with the same config PASS (both limits crossed).

## Known limits

- **OPEN: the whole-run ratio dilutes over a long healthy history.** After many good passes, a
  sudden run of bad passes takes long to push the run above 30 %, so it halts late. Next step: a
  window over the last N articles. That needs a change to `eval/check_halt.py` (our decision, not now).
- **Kept on purpose: a fresh run whose first article is withheld halts at 100 %.** Conservative: a
  person looks at the run before it goes on.
- One extra model call when the budget halts (see above).
- After a `--mock-bad` run, a new run into the same `--out` refuses to start until the file is
  deleted; the commands in CLAUDE.md and README need a fresh `--out` or `rm` first (audit, step 5).
