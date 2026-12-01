# Spec: Hamar lokaldemokrati summaries (Hamar Reader)

## Problem

Hamar kommune publishes public hearings, plan notices, grant calls and council decisions on
<https://www.hamar.kommune.no/lokaldemokrati/>. The page has no RSS feed, no e-mail alerts, no
API and no notifications, and every article is in Norwegian. Articles are taken down when they
expire. Residents who do not check the page regularly, or who do not read Norwegian well, miss
deadlines for comments and applications. Keeping up is recurring manual work: open the page,
find what is new, read it, and pass on the deadline.

The source is small: 10–16 live notices at a time (16 on 22.10, 11 on 05.11) and one or two new
ones a week. The test set therefore grows by saving each new notice (see *Test set*).
Page count on 01.12: checked 01.12.2026 by Member A with Claude (web fetch of the Lokaldemokrati page): 9 articles listed ('Viser 1-7 av 9'), no RSS/e-mail/API, a general Language link to /sprak/.

## Users

- Residents of Hamar, including international residents and students who read English better than Norwegian.
- Neighbourhood associations and voluntary organisations that follow plans and grant calls.
- Anyone who relays municipal notices to others (newsletters, notice boards).

## What the workflow produces

For every new article:

- one Markdown summary in the chosen language: title (translated in its own model call when the
  language is not Norwegian, with the original title below it), publish and expiry dates, a link
  to the original, 3–6 bullet points, and links to the saved source and extracted text; two header
  lines are written by code from the source, never by the model: `Deadline (from source)` and
  `Case number (from source)`, or `not stated` (task 008);
- the cleaned source as JSON (names, e-mail addresses and phone numbers replaced by static English
  placeholders such as `[name removed]`; never the raw HTML);
- every model attempt, with the problems the check found;
- an `INDEX.md` of all summaries, and on request a JSON export for the Hamar Reader app.

## Definition of success

Success has two levels. A run is successful only if both pass.

### Level 1: form and safety, checked by code on every run

`python eval/check_summaries.py --out <run>` exits 0 only if every summary passes:

1. Exactly one summary per article in `state.json`; no duplicates, no orphan files.
2. The header has title, Published, Original article, Summary language and Model.
3. The link is the article's own `https://www.hamar.kommune.no/lokaldemokrati/<slug>` URL, or
   the listing page for an anonymised article (its URL names a person).
4. Published and Expires equal the dates in the saved source.
5. The summary has 3–6 flat Markdown bullet points, none repeated (real runs).
6. No e-mail addresses, phone numbers or personal names in the title or summary.
7. Every date in the summary also appears in the source text (nothing invented).
8. A deadline in the source (a date after "frist", "innen" or "senest") is in the summary.
9. The summary is in the requested language (English or Norwegian).
10. The summary does not say Hamar kommune acts when the source names another body as acting.
11. No bracketed placeholder of the model's own, such as "[date]" (real runs).
12. An English summary uses the glossary's English term, not the Norwegian one; the Norwegian
    word in brackets after the English term is allowed (real runs).
13. A translated title is one line, translated, not much longer than the original, and passes
    checks 6, 7, 11 and 12; the original title in the header equals the saved source. A title
    that still fails after three attempts is replaced by the Norwegian title.

Before the first attempt, code adds short reminders after the article: the language and the
flat 3–6 bullet format, and the responsible body when the source names one other than Hamar
kommune (the same rule as check 10). The pipeline runs checks 5–12 right after the model answers,
plus three checks of its own that `check_summaries.py` does not have:

- every number in the summary is in the source (task 008; independently `eval/check_numbers.py`);
- a number followed by a unit keeps the source's kind of unit, so "4 promille" cannot become "4%"
  (task 019);
- a date the summary gives as a deadline (attached to "deadline", "frist", "by", "until", "innen",
  "senest" and similar) is the deadline code extracts from the source, so an injected deadline
  that is also in the source text cannot pass (task 020).

A failing summary goes back to
the model with the problems, quoting the failing sentence where there is one, for up to three
attempts in total. A summary that still fails is withheld: the summary file and the export
keep the title, dates and link and say there is no summary, and the model's text is kept only
in `attempts/` (task 010; a wrong summary can be worse than none).

### Rejected inputs

An input is rejected before anything is stored or sent to the model, in a live fetch and in replay
alike (task 017): a page that is not a single article, a URL outside `/lokaldemokrati/` (the
listing page is allowed, for anonymised articles), or fewer than 20 words of title, lead and body.
The reason is logged and kept in `state.json`, so it is not retried every pass.

### Kill switch

After every pass, and for model calls also during it, the run is halted when more than 30 % of
its summaries are withheld or it uses more than 4 model calls per article (task 016; limits in
`config.json`). Both are computed over the whole run, as the independent check
`eval/check_halt.py` does. A halted run writes `HALT.json` with the reason, exits with code 3,
exports nothing, and starts no new pass until a person deletes the file.

### Level 2: facts, checked against an answer key

Why: a summary can pass every Level 1 check and still be wrong (03.11: the wrong planner, an
open office day called a "public consultation", an impact assessment the source rules out).

For each article in the test set we write by hand: who is responsible, what is happening,
where, what residents can do, the deadline and the case number. A summary passes if every
statement it makes about these is supported by the key and none contradicts it.

Target for the exam: no unsupported statement about the deadline or the responsible body, and
at most one summary in ten with any other unsupported statement. Scored by hand against the keys
in `eval/keys/` (task 006); the one-command score from task 006 is not built. An LLM judge is
planned on top, measured against the hand scores, with its prompt and failure modes documented.

Results of every run so far are in the report (`report/c2/`, Table 2).

## Test set

- `fixtures/hamar_news/live-2026-11-05/`: the ten notices live on 05.11, cleaned, run offline
  with `python -m harness.hamar_news --replay <dir> --out <run>`. New notices are added as they
  appear, so the set outlives the live page. Replay cleans every saved input again, exactly like a
  live fetch, and does not trust a saved file to be clean (task 011).
- `eval/keys/`: a hand-written answer key for each of the ten notices (task 006). The
  one-command Level 2 score from task 006 is not built; Level 2 is scored by hand.
- `fixtures/hamar_news/perturbed/` with `eval/perturbations.json`, all synthetic: planted
  realistic names, a prompt injection that moves the deadline, a title that names people (must
  be anonymised), and two inputs the workflow must reject (no text; a page outside
  `/lokaldemokrati/`). Checked by `eval/check_perturbations.py`.
- Not built: boundary cases such as a very long notice.

## Constraints

- Public source only; robots.txt (including `Crawl-delay`) is honoured.
- No personal data stored on purpose: authors are never read; the raw HTML is not stored;
  e-mails, phone numbers and personal names are replaced before storage and before the model;
  an article whose title names people is anonymised: the name is replaced in the title, it is
  stored under a hashed slug (`anon-<hash>`) and linked to the listing page, since its URL holds
  the name. Names are found by three heuristics (a known first name, a phrase that introduces a
  person, a following contact detail) plus a local named-entity model (spaCy, `nb_core_news_md`
  for sources, `en_core_web_sm` for English summaries). Real runs stop if the model is missing.
  The model's person spans are filtered: a single word only if it is a known first name, and
  never lowercase words, numbers, URLs or spans with an organisation word, since it labelled
  places such as Børstad and Jernbanebrygga as people. Text is scrubbed until a pass finds no
  new name, because the model labels a name differently once the name beside it is replaced.
  A name can still be missed; the name check and the export filter are the second line.
- Saved inputs keep only what the evaluation needs: title, lead, body text and dates.
- A local model via Ollama, so no article text leaves the machine. Default since 01.12: Qwen 3.5 9B
  (`qwen3.5:9b-q4_K_M`, thinking off, `config.json`); Llama 3.2 3B stays in
  `config.model-small.json` so the comparison in task 015 can be re-run.
- Summaries are not published anywhere automatically; a person reads them before export.

## Out of scope (Compulsory 2)

Council meeting documents (Elements), PDFs attached to articles, and other municipalities.
Other municipalities in Innlandet with a similar notice page (for example Løten) are a possible
extension for the exam.
