# Level 2 check, run 7 (18.11.2026)

Run: `out/run7`, llama3.2:3b, replay of `fixtures/hamar_news/live-2026-11-05`.
Level 1 (code checks): **8/10 passed**, 2 withheld after 3 attempts (`ny-sentrumsplan-er-vedtatt`, `offentlig-ettersyn-mindre-endring-av-sentrumsplanen-1`). `check_numbers` PASS, `check_withheld` PASS.

Level 2 = every fact in the shown summary matches the Norwegian source. **Draft verdicts below were prepared with an AI assistant; each must be confirmed by a group member** (tick the box, or change the verdict). The answer keys in task 006 replace this list later.

| # | Notice | Draft verdict | Evidence (summary vs source) | Confirmed by member |
|---|---|---|---|---|
| 1 | HØP 2027–2030 vedtatt | ✗ wrong fact | Summary: property tax "4% … 5.7%". Source: "4 promille … 5,7 promille" (0.4% and 0.57%), ten times lower. Passed every code check: single digits are not checked by `check_numbers`. | [x] Member B |
| 2 | Har du en bolig å leie ut? | ~ small error | Summary: landlords "are required to" sign directly with the refugee. Source: "Vi ønsker at…" (the kommune would like). Rest correct. | [x] Member B |
| 3 | Høring: kommunedelplan vann og avløp | ✓ correct | All facts and the deadline (17.11.2026) match. Hias is not mentioned (omission, not an error). | [x] Member B |
| 4 | Tjuvholmen pumpestasjon | ✗ wrong facts | Summary: "rectify the existing pumping station". Source: a new station is built and the old one is removed. Summary: "comments will be presented at an open meeting". Source: the plan proposal is presented. | [x] Member B |
| 5 | Veltvegen pumpestasjon | ✓ correct | Facts and deadline (18.11.2026) match. "Flood-safe" became "efficient"; deadline said twice. | [ ] Member B: not confirmed |
| 6 | Ringgata fv. 187 | ✗ wrong facts | Summary: "public consultation starts on November 10 … at the Hamar town hall". Source: an open office day on 10 November at fylkeshuset. Deadline 18.11.2026 and case number 2026/20689 correct. | [x] Member B |
| 7 | Tilskudd inkludering barn og unge | ✗ wrong fact | Summary: "Bufdir will review and rank applications". Source: Hamar kommune ranks them. Deadline 13.11.2026 correct. | [x] Member B |
| 8 | Utbyggingsavtaler Science Park / Jernbanebrygga | ✓ correct | All facts and the date (26.11.2025) match. | [x] Member B |
| – | Ny sentrumsplan er vedtatt | withheld | Failed "sentrumsplan" untranslated 3 times. Nothing shown: correct behaviour. | Member B, changed: "URLs included in articles should only be removed if contains personal names. Otherwise, exempt it from language checks and permit it in the summary." |
| – | Mindre endring av sentrumsplanen | withheld | Failed "bestemmelse" untranslated 3 times; translated title also flagged a name (possible false positive). Nothing shown. | [ ] Member B: not confirmed |

## Totals (draft)

- Fully correct: **3 of 8 shown** (3 of 10 notices). With #2 counted as correct: 4 of 8.
- Shown with a wrong fact: **4 of 8** (#1, #4, #6, #7).
- Withheld: 2 of 10.
- Deadlines and case numbers in the shown summaries: all correct (they are copied by code).

## What it means

Code checks caught what they were built for: invented numbers, missing deadlines (Ringgata, fixed on retry) and untranslated terms. They did not catch wrong meaning: a unit (‰ vs %), who does what (Bufdir vs Hamar kommune), and what happens at a meeting. That is the gap for the white paper and for task 006 (answer keys) and the stress test.

Ideas for new checks (not done):
- Treat "promille" in the source and "%" in the summary as a mismatch.
- Check single-digit numbers when they appear next to a unit.
