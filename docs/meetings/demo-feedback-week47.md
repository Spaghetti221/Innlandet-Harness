# Demo feedback, week 47 (Group 13)

Brief 3.4: "Feedback received during the demonstration, and any failures observed live, must be addressed in the final white paper."

Filled in on 01.12.2026 from an interview with Member B, who answered from memory. "TODO (Member A)" marks what Member B did not remember or did not know.

- **Date:** Thursday 19 November 2026
- **Present:** Member A, Member B, the lecturer and several other groups
- **Run used:** Member B is unsure whether the model or `--mock` was run: TODO (Member A). A quick demo of the app was run in Expo Go.
- **Commit on main:** `a498e53` ("Update model's translation of names"), the last commit on `main` before the demonstration. TODO (Member A): did the demo run from `d98cd03` on Member A's machine?

## Live results

| Check | Result | Notes |
|---|---|---|
| Harness run (`out/demo`) | TODO (Member A) | TODO (Member A) |
| `check_summaries.py` | TODO (Member A) | |
| `check_numbers.py` | TODO (Member A) | |
| `check_withheld.py` | TODO (Member A) | |
| `--mock-bad` + `check_withheld.py --mock --mock-bad-run` | TODO (Member A) | |
| App (shown in Expo Go) | works, with one failure | The language was locked to English; see failure 1. |

## Failures observed live

Member B remembers no other failures.

| # | What failed | Where (step / file) | Why we think it happened | What we will do (task) |
|---|---|---|---|---|
| 1 | The app's language was locked to English; the switch between Norwegian and English display language did not work | The app, in Expo Go | Member B does not know: only Member A has developed the app and the web page. TODO (Member A) | Member B does not know whether it has been handled, and would have liked it fixed. TODO (Member A) |

## Feedback received

Member B remembers no other feedback from the demonstration.

| # | Who | Feedback (as close to their words as possible) | Our response / planned change | White paper section |
|---|---|---|---|---|
| 1 | Someone from another group | Thought that Hamar municipality's web page can be shown with English as the display language | We answered that "it is not possible for the articles" (at least not without external translation). Planned change: TODO (Member A) | TODO (Member A) |
| 2 | The lecturer | Member B does not remember the feedback: TODO (Member A). The lecturer showed support for the project, as they do for all groups. | TODO (Member A) | TODO (Member A) |

Not from the demonstration: the lecturer's feedback on Compulsory 2 (low factual score and name removal that depends on a list) is what we took to heart and have worked a lot on.

## Answers to the questions on slide 11

- Is withholding the right default? Yes, we ended up with it being the safest choice. It was the most important feedback from Compulsory 2, and the reason the system is implemented at all.
- Which failure should we test hardest? Most important is that no personal data gets through the filter. Member B is unsure how much it was discussed.
- Is Level 2 by hand convincing enough? It was not discussed.

## Follow-up

- [ ] Each failure above has a task or a reason it is out of scope
- [ ] Each piece of feedback is answered in the white paper
- [x] Commit this file
