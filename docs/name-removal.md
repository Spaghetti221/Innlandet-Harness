# Name removal: what is caught and what still leaks (task 011)

Measured 30.11.2026 with `python -m harness.hamar_news --replay fixtures/hamar_news/perturbed --mock --out out/pert011`
and `python eval/check_perturbations.py --out out/pert011 --mock`, after replay started cleaning saved
inputs like a live fetch. All names are synthetic.

| Planted name | list + patterns (`eval-baseline`) | + NER (task 013) | in replay before 011 | in replay after 011 |
|---|---|---|---|---|
| after a cue, first name in the list | removed | removed | **leaks** (not cleaned) | removed |
| no cue, first name not in the list | **leaks** | removed | **leaks** | removed |
| lower case ("ola berg") | **leaks** | **leaks** | **leaks** | **leaks** |
| hyphenated first name | removed | removed | **leaks** | removed |
| two names in a title, file says `names_in_title: false` | detected | detected | **leaks into the summary** | anonymised (`anon-<hash>`) |

Before task 011 the replay trusted the saved files, so `check_perturbations.py` failed on every
planted name in every run (`out/compare/*-perturbed`, 30.11) and the two title names reached the shown
summary and the index with Llama 3.2 3B.

## Lower-case names: accepted as a known leak

Task 013 keeps the NER model away from lower-case words, because it labelled place and project words
("avløp", "jernbanebrygga") as people. Lowering that filter brings those false alarms back. Real
notices write names with capitals; a lower-case name is most likely a typo. We accept the leak, report
it, and keep the name check after the model and the export filter as the second line.
TODO (us): confirm this decision, and count the false alarms if we try a rule.

## A lower-case rule that was tried, not merged (Member B, 30.11)

Branch `edvard/tasks-30-11`: a listed first name in lower case followed by one more lower-case word,
leaving out first names that are also words ("per", "dag", "jan"). It removed "ola berg" and gave 0
false alarms in 38,392 words of saved texts, summaries and attempts (237 files; the notices had been
cleaned once already). On ten other synthetic lower-case names it found only 4: the misses were first
names not in the list (3) and first names that are also words (3). It narrows the leak and does not close it.
