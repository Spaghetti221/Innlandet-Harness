# Meeting 7 (Week 47)
Live demonstration, Thursday 19.11.26. Present: Member A, Member B, the lecturer and several other groups.
Written on 01.12.26 from `docs/meetings/demo-feedback-week47.md`, `git log` (18.–26.11) and `tasks/015`.

## Topics discussed
- The harness, run on Member A's machine from commit `d98cd03`: a real-model run (`llama3.2:3b`) on the ten
  saved notices into `out/demo`, in English; also a Norwegian run (`out/demo-no`). A `--mock-bad` run (`out/bad`)
  was made right after it; whether it was shown is not recorded.
- The app, shown briefly in Expo Go.
- Our questions on slide 11:

| Question | Answer |
|---|---|
| Is withholding the right default? | Yes. We ended up with it being the safest choice; it answers the most important feedback from Compulsory 2. |
| Which failure should we test hardest? | Personal data getting through the filter. Member B is unsure how much it was discussed. |
| Is Level 2 by hand convincing enough? | Not discussed. |

Feedback:

| From | Feedback | Our response |
|---|---|---|
| Another group | Thought the municipality's web page can be shown with English as the display language | Not possible for the articles, at least not without external translation |
| The lecturer | Showed support for the project; the content of the feedback was not recorded. Asked afterwards on Canvas (02.12), he said his comments were general and he cannot recall them in detail; his advice: "observe your project from the stranger's viewpoint" | 02.12: answered with the README followed literally on clean clones on two machines (Mac, Windows), the audit before the tag, and Appendix A of the white paper, where every claim was checked against the repository |

## What we learned
- **A green check can still be a wrong fact.** The run wrote 10 summaries in about 68 seconds, withheld none,
  and the harness check said 10/10. The HØP summary still gave "4%" and "5.7%" for 4 and 5,7 promille, ten
  times too high. Found afterwards, not seen live: every check run on 01.12 at `d98cd03` passed it. With the
  unit check of task 019 (built 30.11) the same run gets 9/10.
- **The retry was needed live too.** Three of the ten summaries needed a second attempt (HØP, sentrumsplanen-1,
  Ringgata).
- **Record the demo.** Whether the `eval/` checks were run live, and the lecturer's words, were not recorded.

## Failures observed live
- The app's language was locked to English; the display-language switch did not work. The cause is not
  recorded. Open: a prototype bug in the app that does not affect the harness or the checks.

## Status of the project the same week
- 18.11: tasks 010 and 008 merged; the notices' venue words added to the name filter (`a498e53`); demo
  preparation, run 7 (Level 1: 8/10, 2 withheld) and tasks 018 and 019 written (`d98cd03`).
- `a498e53` was on `origin/main` but not in the copy the demo ran from; merged on 30.11 (`6005800`).
- 19.11, after the demonstration: Qwen 3.5 9B tried on the branch `qwen3.5-9b` (`feff1d5`), which also removed
  the glossary and the untranslated check. Not merged.
- Task 015 (model comparison) was not run this week; its runs are from 30.11.
- No commits from 20.11 to 26.11.

## Open points for the next meeting
- The language switch in the app.
- Other open points agreed after the demonstration: none recorded.

## Action points
| What | Who | When |
|---|---|---|
| Write down the feedback and failures from the demonstration | Member B, with answers from Member A | done 01.12 |
| A check for units (promille vs. per cent), task 019 | Member A | done 30.11 |
| Language switch in the app | none: left open as a prototype bug (Section 5) | open |
