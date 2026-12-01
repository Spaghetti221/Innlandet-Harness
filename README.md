# Innlandet Harness

Two-person course project (KIUA-2003, INN) building an agentic workflow for the Innlandet region.
The problem, users and definition of success are in [SPEC.md](SPEC.md).

## Reproduce a normal run and an eval run

Needs Python 3.11 or newer. Real (non-mock) runs also need Ollama with `qwen3.5:9b-q4_K_M`, the default model
(or `llama3.2:3b` with `--config config.model-small.json`; see *Setup* below); `requirements.txt` installs the spaCy name models they require.

macOS/Linux:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

If activation fails with "running scripts is disabled on this system" (the default in Windows PowerShell 5.1),
run `Set-ExecutionPolicy -Scope Process RemoteSigned` first; it only affects that window.

**Normal run** (live site, about a minute with `--mock`; add `--mock` to both commands if no model is installed,
see *Setup* below for Ollama):

```bash
python -m harness.hamar_news --once --out out/run      # fetch, extract, summarise, check, store
python eval/check_summaries.py --out out/run           # Level 1 check: prints PASS/FAIL, exit 0/1
```

**Eval run** (offline, the same ten saved real notices every time, so results can be compared;
add `--mock` to both commands if no model is installed):

```bash
python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/eval
python eval/check_summaries.py --out out/eval
python -m pytest                                      # offline unit tests
```

**The other checks** (offline, no model; run the replay above with `--mock` first):

```bash
python eval/check_numbers.py --mock --out out/eval
python eval/check_withheld.py --mock --out out/eval
python eval/check_halt.py --mock --out out/eval

python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --mock-bad --out out/bad
python eval/check_withheld.py --mock --mock-bad-run --out out/bad
python eval/check_halt.py --mock --out out/bad

python -m harness.hamar_news --replay fixtures/hamar_news/perturbed --mock --out out/pert
python eval/check_perturbations.py --mock --out out/pert

python harness/probe.py --offline
python eval/check_probe.py
```

Expected: PASS (exit 0), except that the `--mock-bad` run halts (exit 3) and `check_perturbations.py` prints
two FAIL lines and exits 1: the lower-case name "ola berg", an accepted leak (`docs/name-removal.md`).
`check_evidence.py` fails on every run: the evidence files of task 009 are not built. A second run into `out/bad`
is refused until `HALT.json` is deleted.

Level 2 (facts against the source) is not a code check: hand scores and an LLM judge, see `docs/llm-judge.md`.
Results are in the report (`report/final/`).

## Run and test the app (Hamar Reader)

The phone app shows the checked summaries. It needs [Node.js](https://nodejs.org) (LTS) on the
computer and the **Expo Go** app on the phone (App Store / Google Play).

```bash
python -m harness.hamar_news.export --run out/eval     # add --mock for a mock run; writes app/src/data/summaries.json
cd app
npm install                                           # first time only
npm start                                             # starts Expo and shows a QR code
```

- **Phone:** scan the QR code with the camera (iPhone) or with Expo Go (Android). The phone and
  the computer must be on the same Wi-Fi; otherwise use `npx expo start --tunnel`.
- **Browser:** press `w` in the terminal. **iOS simulator:** press `i` (needs Xcode).
- Without an export, the app shows synthetic sample data. After a new export, press `r` to reload.

**Testing the app:** `npm run lint` and `npx tsc --noEmit` (in `app/`), and
`python -m pytest tests/test_export.py` for the export. By hand: the list shows every notice with
its type and deadline; the EN/NO switch changes language; a withheld notice shows no summary; opening a notice shows the bullets and a link to the original; a reminder can be set three
days before the deadline (needs a phone, not the browser). More in [app/README.md](app/README.md).

## Layout

| Path | Purpose |
|---|---|
| `SPEC.md` | Problem, users, definition of success |
| `README.md` | How to reproduce a normal run and an eval run (this file) |
| `CLAUDE.md` | How the coding agent works in this repo |
| `tasks/` | One `.md` per task, each with an acceptance check and a Status line (001–021) |
| `docs/overview.md` | Overview of every module, function, folder and test (Norwegian) |
| `harness/hamar_news/` | The harness: fetch → extract → summarise → store, plus the output check |
| `harness/hamar_news/prompts/` | Context files: the system prompt, and an English glossary of planning terms |
| `harness/hamar_news/data/first_names.txt` | First names used to find and remove personal names |
| `config.json` | Run settings: language, model, intervals, request delay (`config.model-small.json`, `config.model-large.json`: the two arms of the model comparison) |
| `scripts/check.sh` | Task 001: MET Norway probe and `eval/check_probe.py` (`--offline` reads the saved response) |
| `eval/` | Evaluation checks. `check_summaries.py` (Level 1) is the fixed entry point and runs the rules in `harness/hamar_news/check.py`; the other checks import nothing from `harness/`: `check_numbers.py` (008), `check_withheld.py` (010), `check_perturbations.py` (011, 017, 020), `check_halt.py` (016), `check_evidence.py` (009, not built yet), `check_probe.py` (001); answer keys in `eval/keys/` (006). Do not edit without agreement |
| `fixtures/` | Saved inputs, offline and reproducible: `hamar_news/live-2026-11-05/` (ten real notices, cleaned), `hamar_news/perturbed/` (synthetic planted names, a prompt injection, two reject cases), synthetic pages for the unit tests, `met_hamar.json` |
| `docs/meetings/` | Weekly meeting reports (at least 8 for the exam) |
| `app/` | Hamar Reader: Expo phone app that shows the summaries (see [app/README.md](app/README.md)) |
| `judge/` | LLM judge for Level 2 (task 021) |
| `report/final/` | White paper for the exam (LaTeX) and evaluation logs |
| `report/c2/` | Compulsory 2 report (LaTeX, NeurIPS preprint style): `main.tex`, `main.pdf` |
| `docs/prompt-log.md` | Agent output we corrected, challenged or rejected (summary; details per member in `prompt-log-*.md`) |
| `.claude/settings.json` | Shared permission rules for the coding agent |
| `.env.example` | Names of secrets, never values |
| `out/` | Run outputs (git-ignored) |

## Setup

Optional: copy `.env.example` to `.env` if Ollama does not run on this machine. `.env` is never committed.

## Hamar news summariser (`harness/hamar_news`)

Hamar kommune has no API or RSS feed for its "Lokaldemokrati" announcements
(<https://www.hamar.kommune.no/lokaldemokrati/>). This program polls that page, strips
every new article down to its text, removes personal data, and asks a local
**Qwen 3.5 9B** model (default; via [Ollama](https://ollama.com)) to summarise it in a language of
your choice. Each article gets **exactly one** Markdown summary file with a link back to
the original, and an `INDEX.md` lists them all.

### How it finds articles

Article pages have no `/article/` prefix, so it filters in two steps:

1. **URL filter:** links on the listing (and up to `max_listing_pages` pagination pages,
   `?offsetNNN=2` …) are kept only if they are on `www.hamar.kommune.no` and look like
   `/lokaldemokrati/<one-slug>` with no query string or `#anchor`.
2. **Page check:** a fetched page is kept only if it has `og:type = article` and an
   `<article class="… single-article">` element. Only the headline, lead
   (`itemprop="description"`) and body (`itemprop="articleBody"`) **inside that element**
   are extracted, which drops menus, footers and contact boxes. The page author is never
   read. E-mail addresses and phone numbers are replaced with placeholders before
   anything reaches the model.

### Setup

```powershell
python -m venv .venv
.\.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

For real (non-mock) runs, on the machine that runs the model:

```bash
ollama pull qwen3.5:9b-q4_K_M     # the default (config.json); 6.6 GB on disk
ollama pull llama3.2:3b           # only for config.model-small.json and the model comparison
ollama serve                       # listens on http://localhost:11434
```

If Ollama runs elsewhere, set `OLLAMA_URL` in `.env` (see `.env.example`).

### Running

| Command | What it does |
|---|---|
| `python -m harness.hamar_news --once --mock` | One pass, fake summaries (no model needed) |
| `python -m harness.hamar_news --profile test --mock` | Test loop: checks every 30 s, fake summaries |
| `python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --mock-bad --out out/bad` | Fake summaries that always fail the checks, to see them withheld; the kill switch then halts the run (exit 3, `out/bad/mock/HALT.json`), so delete that file or use a new `--out` before running it again |
| `python -m harness.hamar_news --profile test` | Test loop against real Ollama |
| `python -m harness.hamar_news` | **Real run:** checks every 6 h, real Ollama |
| `python -m harness.hamar_news --interval 120 --mock` | Any interval in seconds |
| `python -m harness.hamar_news --set-language Norwegian` | Save the summary language and exit |
| `python -m harness.hamar_news --language German --once` | Save the language, then run |
| `python -m harness.hamar_news --set-model qwen3.5:9b-q4_K_M --think off` | Save the model (and its thinking mode) and exit |
| `python -m harness.hamar_news --model llama3.2:3b --once` | Save the model, then run |

Switching from testing to a real run means dropping `--mock` and `--profile test`.
The intervals live in `config.json` under `profiles`. Stop the loop with Ctrl+C. Instead of
the built-in loop you can schedule `python -m harness.hamar_news --once` with Windows Task
Scheduler or cron.

### Configuration (`config.json`)

| Key | Default | Meaning |
|---|---|---|
| `language` | `English` | Summary language. Set by `--language` / `--set-language` and used by all later runs |
| `ollama_url` | `http://localhost:11434` | Ollama server (`OLLAMA_URL` overrides it) |
| `model` | `qwen3.5:9b-q4_K_M` | Ollama model tag. Set by `--model` / `--set-model`; check the tag with `ollama list` |
| `think` | `false` | Thinking mode sent to Ollama: `true`/`false`, or left out. Set by `--think on/off/unset`; `off` makes Qwen 3.x much faster |
| `num_ctx` | `8192` | Context window requested from Ollama (see below) |
| `max_input_tokens` | `6000` | Article text is cut (at a paragraph if possible) above this estimate |
| `max_listing_pages` | `3` | How many listing pages to scan per run |
| `request_delay_seconds` | `5` | Pause between requests to hamar.kommune.no (the longer of this and the site's robots.txt `Crawl-delay` is used) |
| `max_attempts` | `3` | Attempts per summary, including retries after a failed check (the translated title has its own attempts) |
| `halt_withheld_ratio` | `0.3` | Kill switch: halt the run when more than this share of its summaries is withheld |
| `max_model_calls_per_article` | `4` | Kill switch: halt the run when it uses more model calls than this times its articles |
| `profiles` | `prod` 21600 s, `test` 30 s | Polling intervals |

### Output (`out/`, git-ignored)

```
out/
  source/<slug>.json                      cleaned article and its dates (the raw HTML is never stored)
  text/<slug>.txt                         cleaned article text (what the model sees)
  attempts/<slug>/attempt-N.md            every model answer with the problems the check found
  summaries/<published-date>_<slug>.md    one summary per article (real runs)
  summaries/INDEX.md                      table of all summaries with links
  state.json                              articles already summarised (never redone), rejected inputs
  HALT.json                               only if the kill switch halted the run; a person deletes it
  mock/summaries/…, mock/state.json       same for --mock runs, kept separate
  run.log
```

Each summary file shows the title, publish date, the page's expiry date from the site's metadata
(when the notice leaves the site, often long after the deadline), the deadline taken from the text, a link to the
original article, links to the saved source and text, the language, the model and the time
it was summarised. An article is marked as done only after its summary file has been
written. If Ollama is down or fails, the article is retried on the next run. Mock runs
keep their own state, so they never stop a real run from summarising an article.

### Context window

Llama 3.2 3B supports up to 128k tokens, but Ollama only gives a model a small context
(2048–4096 tokens, depending on the version) unless `num_ctx` is set. Anything over the
limit is cut silently, and the system prompt or the start of the article can be lost.

The longest article at the time of writing (2026-10-29) was about 510 words, roughly
4 KB of text. That is about 1.2k tokens; the typical article is 150–300 words, about
400–800 tokens. With the system prompt and the answer (≤500 tokens), a
summary needs about 2–2.5k tokens (the English system prompt with its glossary is ~700 tokens). **`num_ctx = 4096` is the minimum that is safe; the
default of 8192 leaves room for long hearing notices.** Text over `max_input_tokens` is
truncated, and the summary file says so.

### Personal data

Before anything is stored or sent to the model, e-mail addresses, phone numbers and
personal names are replaced with placeholders. Names are found by three heuristics: a common
first name from `data/first_names.txt` followed by one to three capitalised words;
capitalised words after a phrase such as "rettes til" or "kontaktperson er"; and
capitalised words right before a contact detail ("…, epost:"), plus a local named-entity model
(spaCy `nb_core_news_md`; real runs stop if it is missing). An article whose **title** names
people (for example a prize given to individuals) is anonymised: the names are replaced in the
title too, and it is stored under a hashed slug (`anon-<hash>`) and linked to the listing page,
because its URL holds the name. Saved inputs are cleaned again on replay, like a live fetch.
A lower-case name ("ola berg") is a known leak; see `docs/name-removal.md`.

### Rejected inputs

An input is rejected before anything is stored or sent to the model, in a live fetch and in
replay: a URL outside `/lokaldemokrati/`, or fewer than 20 words of title, lead and body. The log
names the input and the reason, and `state.json` keeps it so it is not retried.

### Checking the output

```bash
python -m harness.hamar_news.check --mock    # mock run
python -m harness.hamar_news.check           # real run
```

The check reads `state.json`, every summary file and the saved source, and fails (exit 1)
if any article breaks a rule: one summary per article, complete header, the link is the
article's own `hamar.kommune.no/lokaldemokrati` URL, Published/Page expires match the source
page, 3–6 flat bullet points with none repeated (real runs), no e-mail addresses, phone
numbers or personal names, **no date in the summary that is missing from the source
text**, **no number in the summary that is missing from the source** (amounts, counts,
case numbers, years; the retry message quotes the bullet and names the number), **the deadline kept** (a date after "frist", "innen" or "senest" in the source
must be in the summary), **the requested language** (by counts of common Norwegian and English words, and for
languages with their own script, such as Ukrainian, by the share of letters in that script) and **the responsible body** (the summary must not say Hamar kommune acts when
the source names another body, e.g. the county, a consultancy or Bufdir), **the unit next to a
number** ("4 promille" must not become "4%") and **a stated deadline equal to the source's
deadline** (so an injected "deadline moved to 1 January 2030" fails, although that date is in the
source text). Failures report
how many names were found, never the names. Runs from before 05.11 stored raw HTML in
`out/html/`; the check still reads it so old runs can be rescored, but those files contain
names and should be deleted when no longer needed.

Two header lines are written by code from the source, never by the model:
`Deadline (from source)` and `Case number (from source)`, or `not stated` when the source
has none.

### Retry with feedback

The same checks run inside the pipeline right after the model answers. If a summary breaks
a rule, the model gets its previous answer and the list of problems and tries again, up to
`max_attempts` (default 3) in total. Each summary file records the number of attempts, and
a summary that still fails is withheld: the file keeps the title, dates and link, says
"No summary: ... Read the original article." and shows no bullets, and the export gives
`"withheld": true` with no bullets. Every attempt is kept in
`attempts/<slug>/`, so a retry that makes a summary worse can be seen. Retries cost extra model calls: at
most `max_attempts` for the summary and `max_attempts` for the title per article. Results also go to `check.json`.

### Kill switch

After every pass, the run halts when more than 30 % of its summaries are withheld or it used
more than 4 model calls per article (`halt_withheld_ratio`, `max_model_calls_per_article`); the
call budget is also checked during the pass. A halted run writes `HALT.json` with the reason,
exits with code 3, refuses to export (`python -m harness.hamar_news.export` exits 3 and writes
nothing) and starts no new pass until a person deletes the file. Independent check:
`python eval/check_halt.py --out <run>` (add `--mock` for mock runs).

### Phone app (Hamar Reader)

`python -m harness.hamar_news.export` turns one or more runs into `app/src/data/summaries.json`
(summaries, dates and links only; summaries in which a name is found are left out). The app in
`app/` shows them in English and Norwegian with reminders before deadlines. Setup and running:
[app/README.md](app/README.md).

### Tests

```bash
python -m pytest
```

The tests run offline against synthetic fixtures in `fixtures/hamar_news/`.
