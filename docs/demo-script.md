# Demo script, week 47 (Group 13)

Live run of the Hamar Lokaldemokrati harness. In English, 20 minutes in total, live run and questions included.
Brief 3.4: the demo is mandatory; feedback and any live failure must be addressed in the white paper.

## Time plan (20 min)

A = Member A, B = Member B. The person who is not speaking watches the clock.

| Time | Slide | Speaker | Content |
|---|---|---|---|
| 0:00–0:30 | 1 Hamar Local Democracy | A | Title, one-line story |
| 0:30–2:00 | 2 The problem | B | Hidden, Norwegian only, deadlines |
| 2:00–3:30 | 3 What residents get | A | Norwegian notice to English summary with deadline |
| 3:30–5:00 | 4 How it works | B | Fetch, summarise, check, reader; withheld if it fails |
| 5:00–13:00 | 5 Live demo | A types, B explains | Run (2.5), checks (1.5), one summary (1), mock-bad (1.5), app in browser (1) |
| 13:00–15:00 | 6 What broke | B | NOK 500m, 10/10 withheld, 3 of 4 names |
| 15:00–16:30 | 7 Results | A | 8/10 checks vs 3–4/10 facts |
| 16:30–20:00 | 8 Next and questions | A, both answer | Next steps, ask for feedback, questions |

Checkpoints: be on the demo slide by **5:00**. If the run is not finished by **8:30**, press Ctrl+C and show `out/run7`. Leave the terminal by **13:00** at the latest.
If you are running late, shorten slide 7 to one sentence; never cut the questions.

## The evening before

```bash
cd ~/PycharmProjects/Innlandet-Harness
git switch main && git pull
source .venv/bin/activate
pip install -r requirements.txt        # spaCy models for NER
```

Rehearsal and backup run (keep the output, take screenshots):

```bash
rm -rf out/run7
python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/run7
python eval/check_summaries.py --out out/run7
python eval/check_numbers.py   --out out/run7
python eval/check_withheld.py  --out out/run7
```

## 15 minutes before

1. Terminal window 1: `ollama serve` (leave it running).
2. Terminal window 2:
   ```bash
   cd ~/PycharmProjects/Innlandet-Harness
   source .venv/bin/activate
   ollama run llama3.2:3b "hi"          # warm the model, then Ctrl+D
   ```
3. Large terminal font (Cmd +), notifications off, slides open on the projector.

## Live (slide 5 "Let’s run it")

| Step | Who | Command | What to say |
|---|---|---|---|
| 1 | A | `rm -rf out/demo` | Every run starts empty, so we never pass on old output. |
| 2 | A | `python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/demo` | Ten real notices, offline replay, local model. Point at the retry lines. About 2.5 min. |
| 3 | B | `python eval/check_summaries.py --out out/demo` | Level 1: the 13 code checks. |
| 4 | B | `python eval/check_numbers.py --out out/demo` | Every number in the bullets is in the source. |
| 5 | B | `python eval/check_withheld.py --out out/demo` | Anything that failed has no bullets. |
| 6 | A | `ls out/demo/summaries` then `cat out/demo/summaries/<slug>.md` | Show "Deadline (from source)" and "Case number (from source)". |
| 7 | A | `rm -rf out/bad && python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/bad --mock-bad` | A fake model that is always wrong. |
| 8 | B | `python eval/check_withheld.py --out out/bad --mock --mock-bad-run` | 10 of 10 withheld. Nothing wrong reaches the reader. |
| 9 | A | `cd app && npm run web` (start it during step 2 in a second window) | Show the result in the app in the browser. Don’t press the reminder button: reminders only work on the phone. |

Optional if there is time: run the perturbed fixtures and `python eval/check_perturbations.py --out <dir>` and say openly which cases still fail (lower-case names).

While step 2 runs (2.5 min), point at the retry lines in the log.

## Backup plan

| Problem | Do this |
|---|---|
| Ollama won't start or hangs | Run step 2 with `--mock` instead and say so. Then show `out/run7` from last night. |
| Run takes too long | Ctrl+C, show `out/run7` and the screenshots. |
| A check fails live | Don't hide it. Read the failure out loud, write it down: it goes in the white paper. |
| Laptop / projector fails | Present from the slides only; the numbers slide has the results. |
| `ModuleNotFoundError` | `source .venv/bin/activate`, then `pip install -r requirements.txt`. |

## After

Write down every piece of feedback and every live failure, with who said it, into
`docs/meetings/` for the white paper.
