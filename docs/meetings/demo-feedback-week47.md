# Demo feedback, week 47 (Group 13)

Brief 3.4: "Feedback received during the demonstration, and any failures observed live, must be addressed in the final white paper."

Filled in on 01.12.2026 from an interview with Member B, who answered from memory. "TODO (Member A)" marks what Member B did not remember or did not know.

- **Date:** Thursday 19 November 2026
- **Present:** Member A, Member B, the lecturer and several other groups
- **Run used:** Member B is unsure whether the model or `--mock` was run. Member A: real model, llama3.2:3b, replay of the ten saved notices into `out/demo` (run.log 19.11 13:37), in English. Also a Norwegian run (`out/demo-no`). A quick demo of the app was run in Expo Go.
- **Commit on main:** `a498e53` ("Update model's translation of names", 18.11 21:36), the last commit on `main` (origin) before the demonstration. Member A: the demo ran from `d98cd03` on Member A's machine (Member A's last commit, 18.11 23:47; the reflog shows no other checkout on 19.11). `a498e53` was on origin but not in Member A's working copy at the demo: it is not an ancestor of `d98cd03` and was merged later in `6005800`.

## Live results

| Check | Result | Notes |
|---|---|---|
| Harness run (`out/demo`) | 10 summaries written in about 68 s (13:37:10–13:38:18), 0 withheld, harness check 10/10 | Three summaries needed a second attempt (HØP, sentrumsplanen-1, Ringgata). Nothing else recorded live. |
| `check_summaries.py` | Not recorded whether it was run live; no output was saved in `out/demo` | The "10/10" was the harness's own `check.json`, written during the run. Re-run on 01.12 with today's checks: 9/10 (HØP, see failure 2). |
| `check_numbers.py` | Not recorded whether it was run live; no output was saved | Re-run on 01.12 on `out/demo`: PASS. |
| `check_withheld.py` | Not recorded whether it was run live; no output was saved | On `out/demo`: PASS (re-run on 01.12, not seen live). |
| `--mock-bad` + `check_withheld.py --mock --mock-bad-run` | A `--mock-bad` run is in `out/bad` (`run.log` 19.11 13:38:36; `state.json`: 10 of 10 withheld). Whether `check_withheld.py` was run on it live: not recorded | On `out/bad`: PASS, withheld 10 (re-run on 01.12, not seen live). |
| App (shown in Expo Go) | works, with one failure | The language was locked to English; see failure 1. |

## Failures observed live

Member B remembers no other failures.

| # | What failed | Where (step / file) | Why we think it happened | What we will do (task) |
|---|---|---|---|---|
| 1 | The app's language was locked to English; the switch between Norwegian and English display language did not work | The app, in Expo Go | Member B does not know: only Member A has developed the app and the web page. Member A: not recorded. The switch is in the demo code (`app/src/components/language-toggle.tsx` at `d98cd03`); no file records why it did not work. | Member B does not know whether it has been handled, and would have liked it fixed. Member A: open: a prototype bug in the app; it does not affect the harness or the checks. No commit after `d98cd03` changes `app/src/i18n.tsx` or `language-toggle.tsx`. |
| 2 | Found afterwards, not seen live: the HØP summary shown in `out/demo` says "4%" and "5.7%" where the source says 4 and 5,7 promille, a tenfold property-tax error | `out/demo`, HØP summary | It passed every check at the time: `check_summaries`, `check_numbers` and `check_withheld` at `d98cd03` all PASS on `out/demo` (re-run on 01.12, not seen live). With today's checks `check_summaries` gives 9/10, `unit_changed` | Caught by the unit check (task 019, built 30.11) when re-run on 01.12 |

## Feedback received

Member B remembers no other feedback from the demonstration.

| # | Who | Feedback (as close to their words as possible) | Our response / planned change | White paper section |
|---|---|---|---|---|
| 1 | Someone from another group | Thought that Hamar municipality's web page can be shown with English as the display language | We answered that "it is not possible for the articles" (at least not without external translation). Planned change: not recorded. | Section 1 ("The recurring need"): "the notices are in Norwegian only"; a general Language link to /sprak/ exists (Member A's page check 01.12, `SPEC.md`). |
| 2 | The lecturer | Member B does not remember the feedback. Member A: not recorded. The lecturer showed support for the project, as they do for all groups. Asked afterwards on Canvas (02.12): his comments were general and he cannot recall them in detail; his advice: "observe your project from the stranger's viewpoint". | 02.12: the README followed literally on clean clones on two machines (Mac, Windows), the audit before the tag, and Appendix A, where every claim was checked against the repository | Section 5 ("The demonstration") |

Not from the demonstration: the lecturer's feedback on Compulsory 2 (low factual score and name removal that depends on a list) is what we took to heart and have worked a lot on.

## Answers to the questions on slide 11

- Is withholding the right default? Yes, we ended up with it being the safest choice. It was the most important feedback from Compulsory 2, and the reason the system is implemented at all.
- Which failure should we test hardest? Most important is that no personal data gets through the filter. Member B is unsure how much it was discussed.
- Is Level 2 by hand convincing enough? It was not discussed.

## Follow-up

- [ ] Each failure above has a task or a reason it is out of scope
- [ ] Each piece of feedback is answered in the white paper
- [x] Commit this file
