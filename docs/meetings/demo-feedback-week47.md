# Demo feedback, week 47 (Group 13)

Brief 3.4: "Feedback received during the demonstration, and any failures observed live, must be addressed in the final white paper."

Fill this in during and right after the demo. The member who is not speaking writes.

- **Date:**
- **Present:** Member A, Member B, (lecturer / other groups)
- **Run used:** live / `--mock` fallback / archived `out/run7`
- **Commit on main:** `git rev-parse --short HEAD` →

## Live results

| Check | Result | Notes |
|---|---|---|
| Harness run (`out/demo`) | | time taken, retries seen |
| `check_summaries.py` | _/10 | |
| `check_numbers.py` | PASS / FAIL | |
| `check_withheld.py` | PASS / FAIL | |
| `--mock-bad` + `check_withheld.py --mock --mock-bad-run` | _/10 withheld | |
| App in browser (`npm run web`) | works / failed | |

## Failures observed live

Write down every failure, even small ones (an error, a slow step, a wrong fact in a summary).

| # | What failed | Where (step / file) | Why we think it happened | What we will do (task) |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |

## Feedback received

| # | Who | Feedback (as close to their words as possible) | Our response / planned change | White paper section |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

## Answers to the questions on slide 11

- Is withholding the right default?
- Which failure should we test hardest?
- Is Level 2 by hand convincing enough?

## Follow-up

- [ ] Each failure above has a task or a reason it is out of scope
- [ ] Each piece of feedback is answered in the white paper
- [ ] Commit this file
