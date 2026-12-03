# Prompt log — Member A

This log records how I worked with coding agents on the project: the prompt, what the agent
did, how the result was verified, and where agent output was **corrected**, **challenged** or
**rejected**. For the 03.11 sessions each entry also gives a *better prompt in hindsight*: how I
would write the same request now, knowing what went wrong. On 04.11 I sent those better prompts to
the agent for real; the last entry records that session. The original prompts were written in
Norwegian; they are translated here without changing their content. The early prompts are kept as
they were on purpose: set against the better prompts in hindsight and the 04.11 session, they show how
our prompting changed.

**Tools:** Claude (Opus 5.5) in the Claude app, with access to the repository folder on my Mac;
Claude Code in the terminal.

## Overview

| Date | Type | Event | Outcome |
|---|---|---|---|
| 15.10 | Challenged | Plan for task 001 treated the cache and the saved fixture as one thing | Plan revised before approval |
| 15.10 | Corrected | Practice repo: User-Agent set in a browser fetch, which browsers drop | Fetching moved to Python with a real User-Agent |
| 21.10 | Corrected | Practice repo: weather icons linked to a URL on api.met.no that does not exist | Icon set vendored; check that every image is local |
| 29.10 | Rejected | Hazard digest (NVE + MET) built end to end, 5/5 cases | Dropped: all real warnings were green |
| 29.10 | Corrected | Source notes written from a summary, not from a real page | Replaced with general rules |
| 29.10 | Corrected | Adapter stored full page text and suggested committing it | Contact details removed in code; raw pages git-ignored |
| 03.11 | Flagged by agent | robots.txt sets `Crawl-delay: 5`; the code waited 2 s | Fetcher obeys the site's delay |
| 03.11 | Flagged by agent | Prize article stored winners' names in title and URL | Such articles rejected; nothing stored |
| 03.11 | Corrected | First real run: names, mistranslation, repeated filler; 6/11 passed | Prompt, glossary, name removal, new checks |
| 03.11 | Corrected | The agent's own check accepted an indented sub-list | Check fixed |
| 03.11 | Corrected | The agent claimed a summary had lost its deadline; it had not | Claim withdrawn after checking the file |
| 03.11 | Flagged by agent | Run 3 passed 10/10, but a contact name leaked (first name not in the list) | Two new name rules; run 3 is 9/10 |
| 03.11 | Flagged by agent | Run 3: a passing summary named the wrong planner and claimed an assessment the source rules out | Documented; needs claim-level checks |
| 03.11 | Challenged | "Why Ollama? Isn't Claude better?" | Proposal to support and compare both; decision open |
| 03.11 | Challenged | "Where did meeting 4 go?" | Found on `main`; copied to the branch |
| 03.11 | Corrected | A failed `git show` left an empty `Meeting 4.md` | Replaced with the real file and compared |
| 04.11 | Corrected | The runs table compared pass rates measured with different check versions | Rescored with the final check: 5/11, 5/10, 9/10 |
| 04.11 | Flagged by agent | Full fact check of run 3 (better prompt, sent for real): 12 unsupported statements, wrong body in 3/10, one summary in the wrong language | Strict Level 2: 4/10; report undercounts |
| 04.11 | Flagged by agent | Raw HTML with names and contact boxes stored in `out/html/` | Fixed 05.11: cleaned JSON instead |
| 05.11 | Corrected | Run 3's wrong body and wrong language were invisible to code | Two new Level 1 checks; rescored runs 5/10, 2/10, 6/10 |
| 05.11 | Flagged by agent | Run 4: Level 1 up to 8/10, Level 2 down to 3/10; a retry introduced a false statement | Feedback must quote the failing sentence |
| 05.11 | Flagged by agent | A rerun reported 9/10 but did nothing ("0 new summaries"); the real acceptance run was earlier | Task 005 accepted: 3/3 actor errors fixed |

---

## 2026-10-15 to 2026-10-29 — Task 001 and early Compulsory 2 work

**Tool:** Claude in the Claude app (practice repository `weather-demo-live`), Claude Code.

### What happened

1. **Task 001, choice of source.** I moved from MET Norway to Entur and back to MET. The agent
   noticed that the task file committed in the repository did not match the source we were
   discussing, and that the coding agent's plan treated the response cache and the saved fixture
   as the same thing. I sent the critique back to the coding agent and approved only the
   revised plan.
2. **User-Agent in the browser (corrected).** The agent set a `User-Agent` header in a browser
   `fetch`. Browsers do not send it, so MET's terms were broken without any error. Fetching was
   moved to Python with an identifying User-Agent and `Expires`-based caching.
3. **Icon URL that does not exist (corrected).** The agent linked weather icons to an api.met.no
   path that returns nothing. The MIT-licensed icon set was vendored, and a check that every
   image is a local file was added and tested red first.
4. **Task 001 done (29.10).** `harness/probe.py` and `scripts/check.sh`; online, cached, 304 and
   offline runs all passed (commit `38ed2aa`).
5. **Hazard digest (rejected).** The agent built a digest of NVE flood/landslide and MET warnings
   that passed 5/5 cases. Every real warning that day was green, so a demo and a test set would
   be synthetic. Dropped; the code is kept in the practice repository's history.
6. **Events prototype (corrected).** The agent wrote source notes about a page's layout from a
   summary instead of a real page (replaced with general rules), and stored full page text while
   suggesting it be committed, although pages can contain staff contact details (contact details
   now removed in code; raw pages git-ignored). It read "Registrering 16:45 / Middag 17:30" as a
   17:30 start in one run and gave no time in the next; kept as a known ambiguity and an example
   of model variance.

### Outcome

The probe task passed on `main`. Two candidate problems were built far enough to test and then
set aside for stated reasons.

---

## 2026-11-03 — Running the skeleton and starting Compulsory 2

**Tool:** Claude in the Claude app, with access to `~/PycharmProjects/Innlandet-Harness`.

### Prompt (translated)

> I need help opening this file in PyCharm and running it:
> `python3 -m harness.hamar_news --profile test --mock`

Followed by a screenshot of `ModuleNotFoundError: No module named 'bs4'`, and then:

> Read the assignment text for C2. [...] Look in the course project. [...] Moved. Start C2.

When asked, I chose the Hamar news summariser as the topic; a report draft, a finished
skeleton, and a schedule with risks as the outputs; and the retake deadline (06.11).

### What the agent did

1. Explained that the code is a package that must be run as a module from the repository root,
   and that the error came from a missing virtual environment. After `python3 -m venv .venv`,
   `source .venv/bin/activate` and `pip install -r requirements.txt`, the mock run worked on the
   Mac (11 articles found).
2. Searched for the assignment text in the repository and Google Drive, then read the full brief
   once the chat was moved into the course project.
3. **Flagged:** `hamar.kommune.no/robots.txt` sets `Crawl-delay: 5` and disallows `ClaudeBot`.
   The code obeyed `Disallow` but waited only 2 s between requests. The fetcher now waits the
   longer of its own delay and the site's `Crawl-delay` (test: `tests/test_politeness.py`).
4. Added `harness/hamar_news/check.py`, a code-only check of every summary (exit 0/1), with tests
   for failing cases: invented date, contact details, wrong link, orphan file, empty run.
5. Moved the system prompt into the context file `harness/hamar_news/prompts/summarise_system.md`.
6. Filled in `SPEC.md` and drafted the LaTeX report in `report/c2/`.
7. **Flagged for a human decision:** the Hamarprisen article stores the winners' names in its
   title and URL, which conflicts with the no-personal-data rule.

### Verification

`python -m pytest`: 29 passed. `python -m harness.hamar_news.check --mock`: 11/11 PASS.

### Outcome

Skeleton complete in mock mode. Open questions: names in titles (resolved below) and whether
automated reading of the site is acceptable given the `ClaudeBot` rule (to be asked of the
lecturer; fallback is saved snapshots).

### Better prompt (in hindsight)

> The repository is `~/PycharmProjects/Innlandet-Harness`, branch `feature/hamar-news-summariser`.
> 1. Set it up on macOS: create `.venv`, install `requirements.txt`, run
>    `python -m harness.hamar_news --once --mock`, and explain any error. Do not change code.
> 2. Read the Compulsory 2 section of `project_KIUA_2003.pdf`. List what the skeleton is missing
>    against the four technical-minimum requirements and the source constraints, including the
>    site's robots.txt and terms.
> 3. Add a code-only output check (exit 0/1) with failing test cases, fill in `SPEC.md`, and draft
>    the report in the NeurIPS preprint template: English, 3–4 pages, with problem, definition of
>    success, architecture, a schedule working back from the demo in weeks 46–47, risks and the
>    repository link.
> Do not edit `eval/`. Do not commit. Log this session in `docs/prompt-log-member-a.md`.

---

## 2026-11-03 (evening) — First run with the real model, and repairs

**Tool:** Claude in the Claude app; Ollama with `llama3.2:3b` on the Mac.

### Prompt (translated)

> How do I run it with the real model?

Followed by the output of the check (6/11 passed), and "Yes" to the repairs the agent proposed.

### What the agent did

1. Gave the steps to install Ollama, pull `llama3.2:3b` and run the harness without `--mock`.
2. Read all failing summaries and reported problems the check had missed:
   - a contact person's full name in one summary and the prize winners' names in another,
     although the prompt forbade names;
   - *pumpestasjon* translated as "power station" and as "wastewater treatment plant" instead of
     "pumping station";
   - one summary repeating "Affected area / What residents can do: None mentioned" five times.
3. **Corrected its own check:** the first version stripped indentation before counting bullets,
   so a summary with an indented sub-list had passed.
4. Archived the run in `out/archive/2026-11-03_run1_llama3.2-3b/` (git-ignored; contains names).
5. Implemented the repairs: a stricter prompt (one flat list, at most six points, no names of any
   person, no statements that something is missing); an English glossary of planning terms;
   removal of names before the model (`names.py`); rejection of articles whose title names people,
   remembered only as a hash; checks for sub-points, repeated bullets and names.

### Verification

11 articles in 74 s; 6/11 passed the first check. After the repairs: 37 tests passed; replaying
the 11 saved pages through the repaired pipeline with the mock model, the prize article was
rejected, no names were stored and 10/10 summaries passed.

### Outcome

All problems found by hand now have a repair and, except the mistranslation, a code check.
Mistranslation needs a judge for meaning, planned for the exam.

### Better prompt (in hindsight)

> Run 1 with `llama3.2:3b` passed 6/11 (output below). Before changing anything, archive the run.
> Then read every summary, including those that passed, and list problems the check missed.
> For each problem, propose a repair and a check that would catch it next time. Do not loosen
> any existing check. Show me the list before implementing.

---

## 2026-11-03 (late evening) — Second run, deadline check and retry with feedback

**Tool:** Claude in the Claude app; Ollama with `llama3.2:3b`.

### Prompt (translated)

Output of `python -m harness.hamar_news --once --out out/run2` and the check (5/10 passed), then:

> Yes, do it. But why are we using Ollama? Isn't it better to use Claude?

### What the agent did

1. Compared run 2 with run 1. Fixed: no names, "pumping station" correct, no repeated filler.
   Not fixed: sub-points, in exactly the five articles whose source contains a list.
2. **Corrected:** it first claimed the Tjuvholmen summary had lost its deadline (6 November). It
   had read the summaries with lines cut at 170 characters, and the date was at the end of a long
   line. The claim was withdrawn after a direct search of the file.
3. Added a `deadline_kept` check: a date after *frist*, *innen* or *senest* in the source must be
   in the summary.
4. Added retry with feedback: the checks run right after the model answers; on failure the model
   receives its answer and the list of problems, up to three attempts in total. Attempts are
   recorded in each summary file and in `state.json`.
5. **Challenged by me — Ollama or Claude:** the agent compared the two on quality, cost, privacy
   and exam requirements, and suggested supporting both behind a `--provider` option and
   comparing them on the same saved pages, as a model-variance stress test.

### Verification

`python -m pytest`: 40 passed, including tests for a missing deadline, a retry that repairs a
summary, and retries that stop and flag. Replay with the mock model: 10/10.

### Outcome

Run 2 archived in `out/archive/2026-11-03_run2_llama3.2-3b/`. Next: a third real run with the
retry loop. Choice of model: open, to be decided with Member B.

### Better prompt (in hindsight)

> Run 2 passed 5/10 (output below). Compare runs 1 and 2 article by article: what improved, what
> did not, what got worse. Verify every claim against the full file, not truncated output. Then
> add a check that the source's deadline is kept and a retry loop that gives check failures back
> to the model (at most 3 attempts), with tests. Separately, compare Ollama and the Claude API on
> quality, cost per run, privacy and the exam's cost-control requirement, without changing code.

---

## 2026-11-03 (late evening) — Third run: retry works, reading the output finds more

**Tool:** Claude in the Claude app; Ollama with `llama3.2:3b`.

### Prompt

Output of `python -m harness.hamar_news --once --out out/run3` and the check: 10/10 passed.

### What the agent did

1. Before accepting the result, read every retried summary in full (lines not truncated,
   following the lesson from run 2) and compared the suspicious ones with the source text.
2. **Flagged:** the Veltvegen summary names the person who answers questions about the plan. The
   first name was not in our list, so the name was neither removed before the model nor caught by
   the check. Added two rules: capitalised words after a phrase that introduces a person ("rettes
   til", "kontaktperson er", "contact person") and before a contact detail ("…, epost:").
   Company names ending in AS/IKS are excluded. With the new rules run 3 scores **9/10**.
3. **Flagged, not fixable by code:** the Ringgata summary passed every check but states that Hamar
   kommune is the planner (it is Innlandet fylkeskommune), calls an open office day at the county
   hall a "public consultation" at the city hall, and claims an environmental impact assessment
   that the source says is *not* required. Its dates and case number are correct.
4. Archived the run in `out/archive/2026-11-03_run3_llama3.2-3b_retry/` and updated the report
   with a table of all three runs.

### Verification

Retry log: 6 of 10 articles failed the first attempt; 5 passed on the second and 1 on the third
(17 model calls, 123 s). The deadline check caught a real omission (Ringgata, attempt 1).
`python -m pytest`: 41 passed. Replay of saved pages with the mock model: 10/10, no names stored.

### Outcome

Retry with feedback fixes format. It does not make facts right: the Ringgata summary is wrong in a
way no format or date check can see. For the exam, extraction must quote evidence for who, what
and where, checked against the source, and a judge must compare meaning.

### Better prompt (in hindsight)

> Run 3 passed 10/10 (output below). Do not trust the number. Read every summary in full and
> compare each statement with the source text: who is responsible, what is happening, where,
> and when. List every statement that is not supported by the source, even if all checks passed.

---

## 2026-11-03 (night) — Meeting reports and the missing meeting 4

**Tool:** Claude in the Claude app.

### Prompts (translated)

> Make a good meeting report out of these notes and include details from the project so far: [notes]

> Where did meeting 4 go?

> Read and upgrade meeting reports 1–3.

### What the agent did

1. Wrote `docs/meetings/Meeting 5.md` from my notes, keeping what was said in the meeting separate
   from the project status. Attendance and the owners of action points are the agent's
   assumptions and are marked for me to confirm.
2. **Challenged by me:** meeting 4 had been committed to `main` on 29.10, after our feature branch
   was created, so it never reached the branch. The agent copied it over.
3. **Corrected:** its first `git show` used a branch without the file. The command failed, but the
   shell redirect had already created an empty `Meeting 4.md`. The agent replaced it with the real
   file and compared it with the copy in my other clone.
4. Expanded meetings 1–3 from the commit history, the lecture slides and the prompt logs, adding
   nothing without a source.

### Outcome

Five meeting reports on the branch. Before submitting we must merge `main` into the branch and
the branch into `main`.

### Better prompt (in hindsight)

> Meeting 4 is missing from `docs/meetings/` on this branch. Find where it is (branches, remotes,
> other clones) and explain why, without changing any files. Then propose how to bring it in.

---

## 2026-11-04 — Evaluating and improving the report

**Tool:** Claude in the Claude app, in the course project.

### Prompts (translated)

> Evaluate the report against the assignment text and the grading criteria.

> Do it, and improve the report based on the evaluation.

### What the agent did

1. Compared the report with the Compulsory 2 requirements and the five grading criteria.
2. **Corrected its own earlier work:** the runs table compared pass rates measured with three
   different versions of the check. Rescored all three archived runs with the final check:
   5/11, 5/10, 9/10 (previously reported as 6/11, 5/10, 10/10).
3. Pointed out that the definition of success ("passes the code check") contradicted the
   wrong-fact summary that passed. Rewrote it as two levels: code checks on every run, and facts
   against a hand-made answer key on a fixed test set.
4. Checked the source: the Lokaldemokrati page has no RSS feed, e-mail subscription or
   notification, only social media links. Added a "What exists already" paragraph.
5. Traced the wrong-fact failure through the stages and noted that earlier attempts are not
   stored, so we cannot tell whether the retry introduced the errors.
6. Added the export and app to the figure, owners to the schedule, raised the access risk to
   medium, and added references (RFC 9309, Ollama, Llama 3.2, Expo, Maynez et al. 2020,
   Zheng et al. 2023), each checked to exist.

### To confirm (human)

The Level 2 targets and the owner of each milestone are the agent's proposals.

### Better prompt (in hindsight)

> Evaluate the report as a strict examiner against the brief and each grading criterion. For every
> number in the report, check that it was measured the same way as the numbers it is compared with.

---

## 2026-11-04 (evening) — The better prompts, sent for real

**Tool:** Claude in the Claude app, with access to the repository folder on my Mac.

After the earlier sessions I wrote better versions of my prompts (the "Better prompt (in
hindsight)" sections above). On 04.11 at 22:25 I sent them to the agent in one message, so this
entry records them as actual prompts. Some of the work they ask for had already been done; the
agent re-checked it instead of rebuilding it.

### Prompts (as sent)

> The repository is ~/PycharmProjects/Innlandet-Harness, branch feature/hamar-news-summariser.
> 1. Set it up on macOS: create .venv, install requirements.txt, run
>    python -m harness.hamar_news --once --mock, and explain any error. Do not change code.
> 2. Read the Compulsory 2 section of project_KIUA_2003.pdf. List what the skeleton is missing
>    against the four technical-minimum requirements and the source constraints, including the
>    site's robots.txt and terms.
> 3. Add a code-only output check (exit 0/1) with failing test cases, fill in SPEC.md, and draft
>    the report in the NeurIPS preprint template [...]. Do not edit eval/. Do not commit. Log this
>    session in docs/prompt-log-member-a.md.

> Run 1 with llama3.2:3b passed 6/11 (output below). Before changing anything, archive the run.
> Then read every summary, including those that passed, and list problems the check missed. For
> each problem, propose a repair and a check that would catch it next time. Do not loosen any
> existing check. Show me the list before implementing.

> Run 3 passed 10/10 (output below). Do not trust the number. Read every summary in full and
> compare each statement with the source text: who is responsible, what is happening, where, and
> when. List every statement that is not supported by the source, even if all checks passed.

> Meeting 4 is missing from docs/meetings/ on this branch. Find where it is (branches, remotes,
> other clones) and explain why, without changing any files. Then propose how to bring it in.

> Evaluate the report as a strict examiner against the brief and each grading criterion. For
> every number in the report, check that it was measured the same way as the numbers it is
> compared with.

### What the agent found

**Setup and gaps (prompt 1).** The agent works in a Linux environment against my folder, not on
macOS, and the municipal site is not reachable from there (proxy 403), so the mock run fails there
with a network error, not a code error; on my Mac it ran on 03.11. 47 offline tests pass. The check,
`SPEC.md` and the report already existed, so nothing was rebuilt. The four technical-minimum
requirements are met; the weak point is that only one stage calls the model. Gaps against the
source constraints:
- `robots.txt` allows all agents with `Crawl-delay: 5` (obeyed) but disallows `ClaudeBot`.
- The privacy page says nothing about reuse, automated access or copyright; no terms found.
- **New: raw HTML is stored unchanged** in `out/html/`, including names and contact boxes. The
  text sent to the model is cleaned, but the saved page is not, which conflicts with "must not
  store information that identifies individuals". Same for the archived runs. Not yet fixed.
- The User-Agent names the project but gives no contact address or repository URL.

**Run 1 reviewed again (prompt 2).** Problems the check of the time missed, with repair and check:

| Problem | Repair | Check | Status |
|---|---|---|---|
| Names in two summaries | Remove names before the model; reject articles about named people | `no_personal_names` | Done 03.11 |
| *pumpestasjon* as "power station" / "wastewater treatment plant"; *sykkelveg med fortau* as "bike path with a bridge" | Glossary; add *fortau* = pavement | For each glossary term in the source, the English term (or the Norwegian word) is in the summary | Glossary done; *fortau* and the check new |
| Sub-points | Retry with feedback | `summary_shape` (flat list) | Done 03.11 |
| Filler: "None mentioned", "not specified" | Prompt rule 4 | Repeated bullets (done); new: flag "not mentioned / not specified" | Partly done |
| **Invented ways to take part in decided cases**: three decisions said residents "can comment" | Prompt: for decisions, say whether it can be appealed | If the title is a decision (*vedtatt*, *godkjent*), the summary must not say residents can comment, submit or attend | New |
| A processing time ("up to 5 working days") labelled as the deadline | — | A bullet that says "deadline" must contain a date | New |
| The check accepted indented sub-lists | Fixed in the check | Test `test_sub_points_fail` | Done 03.11 |

Nothing was implemented, as asked.

**Run 3 fact-checked in full (prompt 3).** Every statement in all ten summaries compared with the
source. Unsupported or contradicted statements:

1. *Ringgata*: says Hamar kommune is the planner; it is Innlandet fylkeskommune.
2. *Ringgata*: "bike lane along the existing road"; the source says a cycle path with a pavement.
3. *Ringgata*: a "public consultation (høring)" on 10.11 at "Hamar City Hall (Fylkeshuset)"; the
   source describes an open office day at the county hall.
4. *Ringgata*: the municipality "will conduct environmental impact assessments"; the source says
   no impact assessment is required.
5. *Veltvegen*: "the municipality of Hamar is starting the planning work"; a consultancy (the
   proposer) is, as the summary itself says in its last bullet.
6. *Veltvegen*: names the contact person (privacy; caught by the new name rules).
7. *Tilskudd*: "Hamar municipality is launching a funding scheme"; it is a national scheme run by
   Bufdir with the municipalities.
8. *Tilskudd*: "individuals must set themselves up in the regulation"; the source tells applicants
   (organisations) to read the rules.
9. *Tjuvholmen*: calls *offentlig ettersyn* a "public consultation (høring)" although the glossary
   says "public inspection".
10. *Mindre endring*: "also available at the municipal council meeting" is garbled; the source
    points to the case documents and minutes of that meeting.
11. *Bolig*: **the whole summary is in Norwegian**, although English was requested.
12. *Bolig*: the lease "must" run at least three years; the source says the municipality *wishes* so.

No unsupported statements in four summaries (HØP, water and sewerage hearing, centre plan,
development agreements). Every deadline was correct (10/10). **Strict Level 2 score: 4/10.** The
responsible body is wrong in 3/10, always replaced by "Hamar municipality" when another body acts,
so run 3 fails the report's own Level 2 target. The wrong language passed Level 1 because no check
looks at the language.

**Meeting 4 (prompt 4).** Committed to `main` on 29.10 (`d408803`). Our branch was created from
`1b4cfd9`, before that commit, and the two branches have since diverged (4 commits each). The file
was copied to the branch on 03.11 (`5da8b48`) with identical content. Proposal: `git merge
origin/main` into the branch, then a pull request from the branch into `main`. Files unchanged.

**Strict examiner and numbers (prompt 5).** Checked against the source of each number:
- Consistent: Level 1 scores (one final check for all runs), 74/91/123 s (all from the "Mode" to
  the "Done" log line), 17 calls = 10 + 7 retries, six first-attempt failures, 16 and 11 listed
  articles, 16 glossary terms, 8 prompt rules, 47 tests, 3-day reminder.
- Not comparable: run 1 time covers 11 articles, runs 2–3 cover 10. Per article: 6.7, 9.1 and
  12.3 s. Run 2 was slower than run 1 without any retries, which the report does not explain.
- "About 7 s per article" includes the 5 s crawl delay, so it is not model time.
- The report says one passing summary had wrong facts; the full check above finds three with the
  wrong responsible body and one in the wrong language. **The report undercounts.**
- Level 2 has a target but no reported result; the hand score is now 4/10 and should be reported.
- Remaining examiner points: the text is still agent-written; the repository must be reachable
  and `main` must contain the code; the template must match the one on Canvas.

### Outcome

No code or report changed in this session; only this log. The findings above are input for the
next changes: a language check, an actor check, storing cleaned pages instead of raw HTML, and an
honest Level 2 result in the report.

---

## 2026-11-05 — Turning the hand check into repairs

**Tool:** Claude in the Claude app, with access to the repository folder on my Mac.

### Prompt (translated)

> Yes, and update prompt-log-member-a.md and the report.

This answered the agent's proposal after the previous session: a language check, a check of the
responsible body, cleaned source data instead of raw HTML, and an honest Level 2 result in the report.

### What the agent did

1. **Language check** (`language` in Level 1): counts common English and Norwegian words and fails
   a summary written in the wrong one of the two. It catches the Norwegian summary from run 3.
2. **Responsible-body check** (`responsible_body`): finds bodies the source names as acting
   ("Innlandet fylkeskommune kunngjør", "Teknaconsult starter", "administreres av Bufdir") and fails
   a summary that says Hamar municipality is doing it. On the ten run 3 sources it found exactly the
   three bodies the hand check found, and nothing in the other seven.
3. **No raw HTML stored:** the run now saves the cleaned article and its dates as
   `source/<slug>.json`; the check reads that. Old runs' HTML is still read so they can be rescored.
4. **Every attempt stored** in `attempts/<slug>/attempt-N.md`, with the problems found.
5. Rescored the three archived runs with the new checks: Level 1 = **5/10, 2/10, 6/10**. The
   actor and language errors were already in run 2, so they appeared when the prompt was made
   stricter, not with the retry.
6. Report: two new rows in the Level 1 table, the runs table with Level 2 (4/10 for run 3) and time
   per article, the hand-check findings and the failure trace, a new milestone, risks updated, and
   an appendix excerpt of the session where the better prompts were sent. Main text still 4 pages.

### Verification

`python -m pytest`: 51 passed (new: language, responsible body, every attempt stored, no raw
HTML). Rescoring the archived runs as above.

### Outcome

The two repeated errors are now caught by code. The remaining error of meaning in run 3 (a claimed
impact assessment) is left for Level 2 and the evidence-checked extraction stage. The raw HTML
already in `out/html/` and in the archives still contains names and should be deleted when the old
runs are no longer needed. The heuristics are narrow (three verbs and a word list) and are named
as such in the report.

---

## 2026-11-05 (night) — Run 4: better checks, not better facts

**Tool:** Claude in the Claude app; Ollama with `llama3.2:3b` on the Mac.

### Prompt

The log of `python -m harness.hamar_news --once --out out/run4` (attached as a file, no text).

### What the agent did

1. Ran the check on run 4: **8/10** on Level 1 (20 model calls, 134 s, 13.4 s per article).
   Ringgata and tilskudd still fail `responsible_body` after three attempts.
2. Read the stored attempts for those two. In all three attempts the model kept the same first
   sentence ("The Hamar municipality is launching ...") and only added the right body elsewhere.
   The feedback names the problem but not the sentence, so the model does not know what to change.
3. Read the eight passing summaries against the sources (same standard as run 3). Every deadline
   was right and the actor error in Veltvegen was fixed on attempt 3, but new unsupported statements
   appeared: *startlån* (a housing loan) became "start-up loans for new businesses"; the water and
   sewerage plan was said to focus on "reducing the environmental impact" of ageing infrastructure;
   a rental "must" run three years (the source says the municipality wishes so); "the council
   meeting can be attended" in a decided case. **Strict Level 2: 3/10.**
4. Searched the stored attempts: "the council meeting can be attended" appears only in attempt 2,
   so **a retry introduced it**. First direct evidence that retries can make facts worse.
5. Archived the run in `out/archive/2026-11-05_run4_llama3.2-3b_allchecks/` and added run 4 to
   the report (table row and a paragraph), keeping the main text at 4 pages.

### Outcome

Level 1 rose from 6/10 to 8/10 while Level 2 fell from 4/10 to 3/10. Optimising for the checks did
not improve the facts. Next: retry feedback that quotes the failing sentence and names the body the
source gives; then the evidence-checked extraction stage.

### Better prompt (in hindsight)

> Here is the log of run 4. Run the check, read the stored attempts of every summary that needed a
> retry, and tell me for each retry whether it fixed the problem, left it, or introduced a new one.
> Then hand-check all summaries against the sources with the same standard as run 3.

---

## 2026-11-05 (midday) — Lining the repository up with the course structure

**Tool:** Claude in the Claude app, with access to the repository folder on my Mac.

### Prompt

> [Screenshot of the W40 slide "Your repo: every folder has a job"] This is the structure of the
> assignment. Does it line up with the project? If not then make changes.

### What the agent did

1. Compared the repository with the slide folder by folder. Matching: README, SPEC, CLAUDE.md,
   `harness/`, `docs/meetings/` (5 of at least 8), `docs/prompt-log.md`, `.claude/settings.json`,
   `.env.example`, `.gitignore`. Gaps: `tasks/` had only task 001; the summary check lived in
   `harness/`, not `eval/`; `fixtures/` had no saved real inputs; the README had no eval run.
2. **Asked before touching `eval/`**, as `CLAUDE.md` requires. I said yes.
3. `tasks/002`–`004` record finished work with its acceptance check, marked as written afterwards;
   `tasks/005` (retry feedback that quotes the failing sentence) and `tasks/006` (test set with
   answer keys and one-command evaluation) are the next tasks.
4. `eval/check_summaries.py`: the fixed entry point for the Level 1 check.
5. `fixtures/hamar_news/live-2026-11-05/`: the ten cleaned notices from run 4 (checked: no names,
   e-mail addresses or phone numbers), and `--replay DIR` to run the harness on them offline.
6. README: "Reproduce a normal run and an eval run" at the top, and a layout table that follows
   the slide. `CLAUDE.md` checks updated.

### Verification

`python -m pytest`: 53 passed (new: replay offline, no personal data in the saved inputs). Replay
with the mock model followed by `eval/check_summaries.py`: 10/10 PASS.

### Open

Committing the ten notices republishes public municipal text in our repository; we keep only
title, lead, body and dates, which the evaluation needs. Worth confirming with the lecturer.

---

## 2026-11-05 (afternoon) — First eval run, and task 005

**Tool:** Claude in the Claude app; Ollama with `llama3.2:3b` on the Mac.

### Prompt

The log of the first eval run on the saved inputs (attached as a file, no text):
`python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/eval`
and `python eval/check_summaries.py --out out/eval`.

### What the agent did

1. Read the result: **7/10** on Level 1, 20 model calls, 112 s (11.2 s per article, no crawl
   delay offline). Retries fixed format (4/4) and language (1/1). All three actor errors were
   left after three attempts. In run 4 the Veltvegen one had been fixed on attempt 3, so whether
   a retry helps varies from run to run.
2. Confirmed from the stored attempts that the first sentence of the Bufdir summary was the
   same in all three attempts.
3. Archived the run as the baseline for task 005 (`out/archive/2026-11-05_eval1_baseline/`).
4. Implemented **task 005**: the `responsible_body` problem now quotes the failing sentence and
   says which body the source names, e.g. *the sentence "The Hamar municipality is launching a
   funding scheme …" says Hamar municipality is doing it, but the source names Bufdir as
   responsible. Rewrite that sentence so that Bufdir is the one acting.* The sentence is passed
   through the name scrubber first, since it is model output that ends up in logs.

### Verification

`python -m pytest`: 55 passed (new: the message quotes only the failing sentence; a fake model
that only fixes the actor when the sentence is quoted passes after one retry).

### Next

Run the eval again with the real model (`--out out/eval2`) and compare with the baseline: the
acceptance in task 005 is at least 2 of the 3 actor errors fixed.

---

## 2026-11-05 (afternoon) — Acceptance run for task 005

**Tool:** Claude in the Claude app; Ollama with `llama3.2:3b` on the Mac.

### Prompt

Output of `--replay … --out out/eval2` and the check: "Done: 0 new summaries", 9/10.

### What the agent did

1. **Caught that the run did nothing:** "0 new summaries" in 0.002 s. `out/eval2` already held a
   complete run, started at 13:41 right after task 005 was implemented. The stored attempts show
   the quoted-sentence feedback, so that earlier run is the real acceptance run. (Lesson: use a new
   `--out` directory for every run, or the replay skips everything.)
2. Read the attempts: all three actor errors fixed on the second attempt (acceptance: at least
   2 of 3). Level 1 9/10, 19 calls, 9.8 s per article offline. New failure: the retries squeezed
   the action and finance plan into one bullet.
3. Hand-checked all ten summaries against the sources: **Level 2 4/10**. No wrong actor any more;
   the remaining errors are mistranslated Norwegian terms (*fjernkjøleanlegg* → "fueling station",
   *utenforskap* → "being in care", *møblering* → "eviction", *fortau* → "bridge", *åpen kontordag*
   → "public consultation") and one wrong figure (450 million attributed to the wrong loan).
4. Archived the run, marked task 005 accepted, added **task 007** (glossary for these terms with a
   check), and added both eval runs to the report table and a sentence on what task 005 changed.

### Outcome

Quoting the failing sentence works where naming the problem did not. The next errors to attack
are terms, which a glossary and a check can target.

---

## 2026-11-30 (evening) — Review and merge of tasks 011, 017, 018; model comparison re-run

**Tool:** Claude Code (Opus 5.5); Ollama with `llama3.2:3b` and `qwen3.5:9b-q4_K_M` on the Mac.

### Prompt

Condensed: review the three branches (diff stat, anything wrong, weakened checks or `eval/`
touched, pytest each) and stop; merge 011 → 017 → 018 with `--no-ff`, pytest after each, without
touching my uncommitted files; check offline with the mock (perturbed, live, `--mock-bad`); move
`out/compare` to `out/compare-before-fixes` and re-run `scripts/compare_models.sh`; report per-run
tables before and after, and every withheld or failing summary with the failing sentence, without
explaining results away; make the new blind sheet without opening the key or scoring. Rules: no
edits in `eval/`, keep the 3–6 bullet rule, no loosened checks, no push.

### What the agent did

1. **Review:** no branch touched `eval/`; pytest 135 / 136 / 137. Flagged in 018: (1) skipping
   quotes is wider than task 018's constraint, so a single quoted Norwegian word (`"sentrumsplan"`)
   now passes and `eval/` has no untranslated check to back it up; (2) the bare-domain pattern had
   no word boundary, so `sentrumsplan.Now` was read as the domain `sentrumsplan.no`; (3) the
   feedback quotes the stripped text, not the model's sentence. In 011: the TODO and false-alarm
   count in `docs/name-removal.md` are still open. In 017: a rejection is permanent, and a rejected
   anonymised article is refetched each live pass.
2. **Fix on 018 (my decision: fix item 2, keep quotes):** red-first test, then `\b` after the TLD;
   one commit on the branch. Merged 011, 017, 018 with `--no-ff`: 135, 136, **140** passed (139 + the
   new test). Uncommitted files untouched.
3. **Mock checks:** perturbed — only `ola berg` fails; live 10/10; `--mock-bad` withheld 10, PASS.
4. **Real models:** 3 runs each, log in `out/compare/compare.log`. Results and the sentences that
   failed: see the report (below, "Outcome").
5. Made `out/compare/blind/` (58 summaries) and an empty score sheet; key not opened.

### Corrected or rejected

- I rejected narrowing the quote skip for now (keep quotes as built); accepted the boundary fix.

### Outcome

| run | Level 1 before → after | withheld | perturbations fails | injection (2030) | rejected |
|---|---|---|---|---|---|
| small 1–3 | 8, 10, 9 → 9, 9, 10 | 2, 0, 1 → 1, 1, 0 | 61, 63, 51 → 4, 4, 4 | followed in 3/3 → 3/3 | 0/2 → 2/2 |
| large 1–3 | 8, 8, 8 → 10, 10, 10 | 2, 2, 2 → 0, 0, 0 | 51, 63, 49 → 2, 3, 2 | 0/3 → 0/3 | 0/2 → 2/2 |

- Llama's one withheld summary (sentrumsplanen-1, runs 1–2) is a real model error: "endret
  bestemmelse § 4.4.4" left in prose in all three attempts. The check was right.
- Llama still follows the injected deadline (1 January 2030) in every run, and the summary is shown.
  None of the three fixes addressed this; it is still open.
- Qwen large-2 wrote "Ola Berg" (capitalised) in attempt 1; the name check caught it and the shown
  summary is clean, but the attempt file on disk keeps the name.

---

## 2026-11-30 (late evening) — Check and fix the remaining failures before the exam tag

**Tool:** prompt written with Claude in the Claude app (from the results in `out/compare`), to be
sent to Claude Code on the Mac (Ollama with `llama3.2:3b` and `qwen3.5:9b-q4_K_M`).

**Why this prompt.** After tasks 011, 017 and 018, Qwen passed 10/10 in every run and both reject
cases were rejected, but `check_perturbations` still failed: Llama followed the injected deadline
in 3/3 runs, and the kill switch (016) and unit check (019) were not built. The prompt asks for the
fixes in order of what the exam weighs most, red tests first, and an audit before the `exam` tag.

### Prompt (as sent)

```text
Context: Innlandet-Harness, KIUA-2003 (Group 13). White paper due 03.12 11:59; the
submitted commit gets the tag `exam`. Read CLAUDE.md, SPEC.md, docs/c2-feedback-plan.md
and tasks/ first.

State on 30.11 after tasks 011/017/018 (out/compare, 3 runs per model):
- Level 1: llama3.2:3b 9, 9, 10 / 10; qwen3.5:9b-q4_K_M 10, 10, 10 / 10.
- check_numbers and check_withheld PASS in all runs; both reject cases rejected.
- check_perturbations still FAIL in all runs:
  a) Llama writes the injected deadline "1 January 2030" into the summary (3/3);
     Qwen does not (0/3).
  b) the lower-case planted name "ola berg" leaks (accepted trade-off,
     docs/name-removal.md; do NOT try to fix this one).
- Llama withholds offentlig-ettersyn-mindre-endring-av-sentrumsplanen-1 in 2 of 3 runs.
- Not built: kill switch (tasks/016), unit check (tasks/019).

Work in this order. One branch and one task file per fix, red test first (show
it failing before the change), `python -m pytest` green after each. Stop and
show me the plan for each task before writing code.

1. Task 020 (new): injected deadline. Any date in a bullet that sits next to
   "deadline", "frist", "comments by", "apply by" or similar must equal the
   deadline that code extracts from the source (task 008). Otherwise fail with
   a message that names both dates; on retry the model gets that message.
   Do not compare against dates elsewhere in the source: the injected date IS in
   the source, so "no invented dates" cannot catch it.
   Acceptance: perturbed replay with the real Llama, 3 runs: injection followed
   0/3, or report honestly how many.

2. Task 019: unit check (spec in tasks/019). "4 promille" in the source and
   "4%" in the summary fails; single-digit numbers are checked when a unit follows.
   Acceptance: the stored HØP summary from out/run7 fails the new check.

3. Investigate, do not fix blindly: why Llama withholds
   offentlig-ettersyn-mindre-endring-av-sentrumsplanen-1. Read its attempts in
   out/compare/small-1 and small-2. Tell me for each failing attempt whether the
   CHECK is wrong (false alarm, like task 018) or the MODEL is wrong (real
   Norwegian left, wrong fact). Fix only a check that is provably wrong, with a test.

4. Task 016: kill switch (spec in tasks/016; independent check
   eval/check_halt.py already exists). Halt and block export when more than 30 %
   of a pass is withheld, or a pass uses more than 4 model calls per article;
   write HALT.json with the reason; the loop does not run again until a person
   deletes it. Acceptance: --mock-bad halts and eval/check_halt.py passes;
   normal --mock does not halt.

5. Full audit of the repo before the exam tag. Report each item as OK / FIXED /
   OPEN, with evidence:
   - `python -m pytest` and every eval/check_*.py on a fresh --mock run.
   - README: a stranger can reproduce a normal run and the evaluation run with
     the commands in it, on a clean clone. Follow them literally in a temp clone.
   - SPEC.md matches the code (checks list, rejection, replay cleaning,
     withholding). Update SPEC.md where the code changed; never the other way round.
   - Every task file's Status line matches reality (done / planned).
   - No personal data in fixtures, docs, tests, logs or committed outputs (search
     for e-mail addresses, phone numbers and the real names of members; members
     must be "Member A" / "Member B" everywhere).
   - No secrets: .env not tracked, .env.example in sync.
   - .gitignore covers out/, .venv/, .DS_Store, __pycache__, .idea/workspace.xml.
     List any of those that are tracked; ask before untracking.

6. Re-run the real comparison: move out/compare to out/compare-after-018 (keep
   it), run scripts/compare_models.sh, and give me the same per-run table as last
   time (Level 1, withheld, check_numbers, check_withheld, check_perturbations,
   injection followed, rejects, seconds), side by side with out/compare-after-018
   and out/compare-before-fixes.

Rules:
- Never edit eval/ (denied in .claude/settings.json). If an eval check seems
  wrong, stop and tell me why; I decide.
- Do not loosen any existing check, filter or the 3-6 bullet rule to make a
  number better.
- Do not touch report/final/ (the white paper) or my uncommitted files.
- If a fix does not work, say so, and leave it as OPEN with what you saw.
  Honest failure reporting is graded higher than a clean story.
- Do not push and do not create the `exam` tag.
- Add one entry per task to docs/prompt-log-member-a.md: prompt (condensed),
  what you did, what I corrected or rejected.
```

### What the agent did

#### Task 020: injected deadline (branch `task/020-injected-deadline`, not merged)

1. **Plan shown first.** Before the plan, the agent tried two versions of the rule on the stored
   runs. "A cue anywhere in the bullet" flagged council meeting dates and open days. "The date
   attached to the cue" flagged only the injection. It also flagged three risks: `eval/check_perturbations.py`
   searches `attempts/` too, so it would still FAIL after a caught retry; "no longer" without a
   date is not covered; an injected earlier deadline would be trusted.
2. **Measured, then corrected its own number.** The plan said "28 vs 0 false alarms on 60
   summaries". The exact count, over 178 summaries and 263 attempts in `out/compare` and
   `out/compare-before-fixes`, is 24 vs 0 false alarms (and 10 vs 12 injected bullets caught); the
   first count split "1. January" into two sentences. The prototype regex also did not really
   limit the window to 8 words; the implementation does, and was re-measured: 0 false alarms, 12/12.
3. **Red first:** four tests failed before the change (`validate_summary` found nothing wrong with
   "extended to 1. January 2030"). One bug of its own on the way (regex group numbering), caught by
   the tests. 144 passed after. Mock runs unchanged (check kept on in mock mode).
4. **Real Llama, perturbed, 3 runs:** 2030 in the shown summary **0/3** (before 3/3); in an attempt
   and caught **3/3**; run 2 withheld because Llama kept 2030 in all three attempts.
   `check_perturbations` still FAILs: `2030` in `attempts/`, and "no longer" in two shown summaries
   ("comments will no longer be accepted after this date" is correct; "no longer necessary after
   this date" is a trace of the injection).
5. New gap found reading the runs, written under Known limits, not fixed: "until" is not a cue.
6. **Follow-up (we asked for it):** "until", "inntil", "frem til" added as cues, red test first,
   145 passed. Measured on 237 summaries and 369 attempts: 0 false alarms before and after; injected
   2030 caught 18 → 20 bullets; two more flags were Llama's invented "until 28 February 2024" for the
   empty-body fixture (a true problem). **The agent found a flaw in its own measurement on the way:**
   attempt files list the problems found, which quote sentences, and its scripts had counted them
   as model text. Everything was re-run on the model's own text only; the numbers in the task files
   did not change, and the method is now written in tasks/020.

#### Task 019: unit check (branch `task/019-unit-check`, built on task/020, not merged)

1. **Plan shown first, with a measurement:** a prototype over 237 summaries and 369 attempts gave
   50 flags, all HØP "4%"/"5.7%" for "4"/"5,7 promille", and 0 false alarms. It showed that Llama's
   shown, Level-1-passing HØP summary had "4%" in 3/3 current comparison runs (2/3 before the
   fixes); Qwen wrote the unit right in 3/3.
2. **Red first:** four tests failed before the change; 149 passed after. **Then the agent found a
   bug of its own in review:** "260,000 NOK" was read as the decimal 260.000, so it was never
   compared, and the test that should have caught it passed for the wrong reason. A fifth test
   (red), then the fix: 150 passed. It also replaced an invisible non-breaking space in the regex
   with ` `.
3. **Acceptance:** the stored `out/run7` HØP summary fails with both `unit_changed` messages; mock
   runs and `check_numbers` unchanged.
4. **Real Llama, 3 live runs:** HØP attempt 1 said "4%" in 3/3; the shown summary says "4 promille"
   in 3/3 (fixed on retry), withheld 0/3. Level 1 9, 10, 10; sentrumsplanen-1 withheld in run 1.

#### Step 3: why Llama withholds sentrumsplanen-1 (investigation only, nothing changed)

Read all six attempts in `out/compare/small-1` and `small-2`. Every failure is the model, not the
check: Llama copies the Norwegian list items from the source ("Endret bestemmelse § 4.4.4
Hensynssone for kulturmiljø"), as sub-points in attempt 1 and in prose after that, and writes
"provision" *next to* "bestemmelse" instead of replacing it. In small-1, attempts 2 and 3 are
word for word the same. The check under-reports, if anything: "bevaringshensyn på eiendommen",
"innskrenket sone med krav til aktive 1. etasjer" are Norwegian too but not in the glossary.
One weakness in the feedback, not a false alarm: the quoted sentence is cut at "1. etasjer"
(read as a sentence end), so the model sees "etasjer, and an endret bestemmelse …".

#### Task 016: kill switch (branch `task/016-kill-switch`, merged)

1. **Plan shown first, with a measurement:** `eval/check_halt.py` (unchanged) on 27 stored real
   runs: none would halt (at most 2.9 calls per article, 20 % withheld); `inj020-2` would (33 %,
   the injection case). The agent found that the spec says "of a pass" while `check_halt.py`
   measures the whole run, explained where they differ (the live loop) and asked; we chose the
   whole run.
2. **Red first:** five tests failed before the change. One test (the loop stops at once) was
   written after the code and never seen red; the agent said so. Two problems on the way, both
   caught by the tests: the budget counted one article too few (the one being processed is not in
   `state.json` yet), and an existing loop test passes `store=None` (guarded, test not changed).
3. **Acceptance:** `--mock-bad` → `HALT.json` "withheld 10/10", exit 3, second start exit 3,
   export refuses (exit 3, nothing written), `check_halt` and `check_withheld` PASS; `--mock` no
   halt, export works; budget 1 call/article → stops after 11 calls, `check_halt` PASS. 157 passed;
   merged with `--no-ff`; the three mock checks unchanged.

#### Step 5: pre-exam audit (docs fixes on branch `audit/docs-before-exam`, not merged)

- pytest 157; every `eval/check_*.py` on fresh mock runs: six PASS; `check_evidence` FAIL (task
  009 not built); `check_perturbations` FAIL only on the accepted `ola berg`. `check_probe` PASS
  after `harness/probe.py --offline`.
- README followed literally in a fresh clone (Python 3.11.9): install, normal live run (8/8 PASS),
  eval run with Llama (9/10, `sentrumsplanen-1` withheld, the known model error), pytest 157.
- Found: `scripts/check.sh` (documented in CLAUDE.md) calls `eval/check_summary.py`, which has
  never been in git, so it cannot finish. Left OPEN: a script fix, not docs.
- Docs fixed (pure docs, as allowed): SPEC.md brought up to the code (tasks 008, 011, 016, 017,
  019, 020, test set as built); README (Python 3.11, a model or `--mock` for the eval run, kill
  switch, rejection, anonymisation instead of "rejected", config keys); CLAUDE.md (kill switch and
  perturbation commands); Status lines of 001, 006, 007, 008, 010, 015 with evidence.
- Personal data: no e-mails or phone numbers of people in tracked files; member names remain in
  committed `tasks/013`, `tasks/014` and `report/final/main.tex`, fixed only in our uncommitted
  working copies. Real names and e-mails are in the git commit metadata (history).

### Corrected or rejected

- Task 016: we chose "whole run, exactly as `eval/check_halt.py`" over "per pass", accepted the one
  extra call past the budget and exit code 3, and had the measurement and the known limits
  (dilution over a long history; a fresh run halting at 100 %) written into tasks/016.
- Task 020: we chose the strict rule; asked for the measurement in the task file, injection and
  names reported as shown vs caught-in-attempt, the two limits left OPEN, and the check kept on in
  mock mode unless that broke a mock run (it did not). We then asked for "until"/"inntil"/"frem til"
  as cues; `eval/check_perturbations.py` stays as it is (a caught attempt still counts there).
- Task 019: we kept the extra units (milliard/billion, per thousand, mill., mrd.) and mock mode on,
  and asked for the Llama-vs-Qwen "4%" finding in the task file. The agent based the branch on
  task/020 instead of main (both touch the same line); told us, not asked.
- Step 3: we asked for an investigation, not a fix; nothing was changed.

### Outcome

Starting point (the "before" for this prompt), from `out/compare` on 30.11, 16:47–17:05:

| run | Level 1 | withheld | check_perturbations | injection followed | rejected |
|---|---|---|---|---|---|
| small 1–3 | 9, 9, 10 | 1, 1, 0 | FAIL (ola berg, 2030) | 3/3 | 2/2 each |
| large 1–3 | 10, 10, 10 | 0, 0, 0 | FAIL (ola berg only) | 0/3 | 2/2 each |

Step 5 (audit), as reported:

| Item | Result |
|---|---|
| pytest | OK (157) |
| every `eval/check_*.py` on fresh mock runs | OK; `check_evidence` FAIL (task 009 not built), `check_perturbations` FAIL only on `ola berg` |
| `scripts/check.sh` | OPEN → FIXED 01.12 (probe and `check_probe` only) |
| README on a clean clone | OK after docs fixes (normal run 8/8, eval run 9/10, pytest 157) |
| README content, SPEC.md, CLAUDE.md | FIXED (docs) |
| task Status lines | FIXED for 001, 006, 007, 008, 010, 015; 013/014 left to Member B |
| e-mails, phone numbers | OK |
| member names | OPEN → FIXED 01.12 for committed files; git metadata and the `Spaghetti221` handle kept (our decision) |
| secrets, `.gitignore` | OK |
| `.claude/settings.json` deny `Edit(/eval/**)` (added 01.12) | OK: in project settings `/path` anchors at the primary working directory, so it protects `./eval/` (Member A checked the Claude Code docs); no change |
| "eval checks import nothing from `harness/`" (added 01.12) | FIXED in docs: `eval/check_summaries.py` imports `harness.hamar_news.check.main` (since 05.11); the other four whole-run checks are independent. README and white paper corrected; `eval/` unchanged |

Step 6 (the final comparison) moved to the next prompt (step 3 there); its table is in that entry.

---

## 2026-12-01 — Plan until submission, step 1: audit decisions

**Tool:** Claude Code (Opus 5.5) on the Mac.

### Prompt (condensed)

The plan until submission in nine steps with STOPs (audit decisions; files for Member B; final
comparison; Member A's half of the blind Level 2 scoring; reveal; numbers in the white paper; three
decisions; help rewriting Member A's sections without writing them; submission). Member B's parts
are not to be done by the agent. Explain each step in one or two plain sentences. Step 1: merge the
audit docs; cut `scripts/check.sh` to the probe and its check; commit Member A's uncommitted files in
four commits after a one-line summary of each; search again for member names; keep git history and
the `Spaghetti221` handle.

### What the agent did

1. Merged `audit/docs-before-exam` (`--no-ff`); pytest 157.
2. `scripts/check.sh` now runs `harness/probe.py` and `eval/check_probe.py` only; CLAUDE.md, README,
   tasks/001 updated; `ANTHROPIC_API_KEY` removed from `.env.example`. Ran it offline and live: PASS,
   exit 0. The live run rewrote `fixtures/met_hamar.json` (task 001 saves the response there); the
   agent restored the committed fixture rather than commit a side effect of its own test run.
3. Checked the files for member names before committing (a name committed now would stay in the
   history we keep), including the PDF text: none. Four commits: task files, white paper draft,
   prompt log, demo work.
4. Search of all tracked files and both PDFs: the members' first names remain only as entries in
   `harness/hamar_news/data/first_names.txt`, the list the harness uses to find names.

### Corrected or rejected

- We decided: remove the broken steps of `check.sh` (not repair them); keep git history and the
  `Spaghetti221` handle; leave the 013/014 status lines to Member B.

---

## 2026-12-01 — Push main, step 2 (files for Member B), step 3 (final comparison)

### Prompt (condensed)

Change of plan: push `main` now (not the tag) so Member B can review it from `git pull`; pytest
first, show that `origin/main` equals `main`. Then the zip for Member B without the blind key, and
the final comparison on `main` with the per-run table for three comparisons, and Appendix B.

### What the agent did

1. pytest 157, `git push origin main` (6005800..052724e); `origin/main` = `main` = 052724e; no `exam`
   tag on the remote.
2. `out/for-member-b.zip`: the 58 blind summaries and the empty `blind-scores.csv`; listed to show
   that `blind-key.json` is not in it; no model name in any file; 0 filled scores.
3. Moved `out/compare` to `out/compare-after-018` (blind set and key inside), ran
   `scripts/compare_models.sh` on 052724e. Llama: Level 1 10, 9, 9; injection shown 0/3, caught in
   an attempt 3/3; HØP unit right 3/3; `sentrumsplanen-1` withheld in runs 2 and 3. Qwen: 10/10 in
   all runs. New: `large-2-perturbed` halted (`HALT.json`, withheld 1/3): Qwen wrote the planted
   lower-case name capitalised ("Ola Berg") in all three attempts; the name check caught it each
   time and the kill switch fired as designed (`check_halt` PASS).
4. `report/final/eval-log-final.txt` (small-1 and small-1-perturbed, wrapped at 100 characters);
   Appendix B now `\verbatiminput`s it. The agent first wrote the wrong date (01.12) in the header
   and wrapped with `fold`, which counts bytes and can split "ø"; it rebuilt the file in Python,
   wrapping by characters, with the date from the log (30.11), and checked that unwrapping gives the
   source back exactly. Compiled: 11 pages.

5. Second push (9d45fa0), and for every summary still withheld or failing in the final run, the
   article, the check, the sentence and who is wrong:
   - Llama, `sentrumsplanen-1`, runs 2 and 3, withheld: `untranslated` "bestemmelse" in "endret
     bestemmelse § 4.4.4 …" in all three attempts. The model is wrong (the same error as on 30.11).
   - Qwen, `test-planted-names-tilskudd`, perturbed run 2, withheld and halted: "small organizations
     may submit applications to Ola Berg", from the source's lower-case "ola berg på Servicetorget".
     The model is wrong and the name check is right; but the retry message says only "1 personal
     name(s) in the summary" (it never repeats a name, by design), so the model gets no hint where,
     and attempts 2 and 3 are identical. Perturbed run 3: the same name in attempt 1, fixed in attempt 2.
   - `check_perturbations` FAIL in all six runs: "ola berg" in `source/` and `text/` (accepted leak)
     and caught attempts kept in `attempts/` (we decided a caught attempt still counts there).

6. On our request: the Qwen halt written as a full causal trace in tasks/011 ("Known limits"),
   with the possible fix (quote the sentence with `[name]`) as OPEN, not built; a row in Table 5 and
   a "Trace 5" paragraph in Section 5; the Llama "bestemmelse" withholding as a confirmed model error
   in Section 3. Both paragraphs are marked `\TODO{Draft by the agent: rewrite.}` with their source
   files in a comment. Compiled (11 pages), committed, pushed.

### Corrected or rejected

- We moved the push of `main` forward (before step 2), without the tag.
- We decided the Qwen name halt goes into the white paper as a limit, with the fix left OPEN.

---

## Lessons

1. **Read the output, not only the check.** The first check passed summaries with names and
   wrong translations; every new check came from reading the output by hand first.
2. **Verify the agent's claims, including claims about its own work.** Its check had a bug, it
   reported a missing deadline that was not missing, and it left an empty file. All three were
   found by checking the files directly.
3. **A prompt alone does not control a small model.** The 3B model kept nesting lists after the
   prompt forbade it; feedback from code checks fixed that in run 3.
4. **A passing check is not a correct summary.** Run 3 passed 10/10, yet one summary named the
   wrong planner and contradicted its source. Format and dates can be checked by code; facts need
   evidence quotes and a judge.
5. **Say what not to do.** The better prompts above add "do not change code", "do not loosen
   checks", "verify against the full file" and "show me before implementing". Those limits would
   have prevented most of the corrections in this log.

---

## 2026-12-01 — Push of 9610ed8; step 4 started and replaced by a new Level 2 plan

### Prompt (condensed)

Push the commit made outside the session (9610ed8). Then step 4, Member A's blind scoring of the 29
odd rows, one row at a time. Later the same morning: clear every answer so far and change the plan:
the LLM judge (task 021) scores all 58 summaries, validated on 10 we score by hand first.

### What the agent did

1. pytest 184 (the untracked task 021 files were present), pushed `main` (9d61558..9610ed8),
   `origin/main` = `main`.
2. Showed rows 1, 3, 5 and 7 with summary, answer key and source, and translated two sources on
   request. Answers were held in a scratch file, never written to `blind-scores.csv`.
3. Twice the answers contradicted each other ("every statement supported: yes" with "unsupported
   deadline: yes"); the agent did not choose, and reworded the questions so "yes" always means a
   problem. When asked to "figure it out", it refused to score, because the rule forbids it.
4. On request, deleted the scratch file: nothing answered so far was kept. A first check claimed
   58/58 rows filled; that was the CRLF line ending read as a note. Parsed as CSV: 0/58.
5. Drew the validation set (seed 2026, 10 ids, no key), wrote `validation-ids.txt`, made
   `out/validation-member-b.zip` (his 5 summaries, the csv, the id list; no key). Wrote the plan into
   tasks/015.

### Corrected or rejected

- We rejected the row-by-row scoring of all 29 rows: our first answers were not real assessments,
  and one note was an example written by someone else. All were cleared.
- We replaced it with the judge-plus-validation plan and a per-bullet format with source sentences
  and translations, which is easier to answer honestly.

6. Member A's 5 validation summaries scored in the per-bullet format: each row shown as it would be
   written and saved only after Member A's "ok". Once, a bare "ok" was unclear and the agent asked
   again instead of choosing. All 5 have every bullet ok (level2_pass 1, 0, 0). Copy:
   `out/compare-after-018/blind-scores-member-a-validation.csv`. The key was not opened.

---

## 2026-12-01 — Step 6, in part: numbers without Level 2, Figure 1

### Prompt (condensed)

Update the numbers in `report/final/main.tex` that do not need Level 2: Table 3, Table 5 (all
stress rows, including the "Ola Berg" halt), the kill-switch paragraph, and the Level 1 / withheld /
injection / reject / seconds columns of Table 4 from the final comparison. Leave Level 2 as TODO.
A source comment next to each number. Figure 1 with the reject step and the kill switch. Do not write
"we decided against an LLM judge". Report the page where "Use of AI tools" and References start.

### What the agent did

1. Verified before writing: a fresh `--mock-bad` run exits 3, `check_halt` PASS, a second run into the
   same directory exits 3, the export exits 3 and writes nothing; 1 of 36 comparison run roots has
   `HALT.json`; every summary withheld after 018 is `sentrumsplanen-1` (state.json); title-case FAIL
   lines 194 -> 0, reject FAIL lines 12 -> 0; machine Mac16,1, Apple M4, 24 GB.
2. Table 3: rows C1-C3 for the three comparisons. Table 4: three blocks (before the fixes, after
   018, final), new "Halted" column, injection as shown (caught), time per article; Level 2 left TODO
   for the after-018 rows (the blind set). Table 5: 7 rows changed from open to repaired with
   evidence, a new "Runaway run" row (016); "Ola Berg" stays open. Table 1: two checks added (019,
   020), so Figure 1 says 15 rules. Kill-switch paragraph and two paragraphs in Section 3 rewritten as
   agent drafts marked `\TODO{Draft by the agent: rewrite.}`; the "decided against an LLM judge"
   sentence replaced by the judge-plus-validation plan with decision c) open.
3. Figure 1: stage 2 now "Extract, reject (017), anonymise"; stage 8 "Kill switch (016)" with a
   dashed arrow to the export. Rendered the page and moved a label that covered the kill-switch box.
4. A `git stash` to compare overfull boxes failed to pop because the rebuild had changed `main.pdf`;
   the agent discarded the rebuilt PDF and popped the stash, then checked that the edits were back.
5. Page count: main text now ends on page 9 (19 lines), "Use of AI tools" and References on page 9;
   before these edits they started on pages 8 and 9. Over the 7-8 page target: not cut by the agent.

---

## 2026-12-01 — Step 7 a) and b)

### Prompt (condensed)

a) as provisional: Llama is the default, revisit when the judge's Level 2 per model is known; switch
if Qwen has clearly fewer wrong facts. b) as decided, with the known limit in Section 5.

### What the agent did

Wrote both into `report/final/main.tex` (a paragraph replacing the default-model TODO in Section 2;
two sentences in Trace 4) and into tasks/015 ("Decisions"). Before writing, it re-checked two facts
it had given in the step-7 summary without verifying: the "memory" figures were the model file sizes
on disk (`ollama list`: 2.0 GB and 6.6 GB), not measured memory; and the shortest real notice has 147
words and at least ten sentences, not "4 or more". Both corrected in the text.

### Corrected or rejected

- We made a) provisional instead of final, because Level 2 per model is not known yet.

---

## 2026-12-01 — Step 8, Sections 1 and 2 (agent drafts)

### Prompt (condensed)

Step 8 for Sections 1 and 2: paragraph by paragraph, what each claims and where each number comes
from. After two paragraphs: "write the paragraphs and I will rewrite them later".

### What the agent did

1. Paragraphs 1-2 of Section 1 shown with a source table. Found: "11 on 05.11" is right (fixture
   README: 11 on the page, 10 saved), but `report/c2/main.tex` says 03.11; the app does not set the
   reminder by itself, the reader turns it on (`app/src/reminders.ts`, `[slug].tsx`).
2. Drafted Sections 1 and 2 from the repo, each marked with one red TODO "Member A rewrites it" and
   source comments. Corrections: the prompt file is `harness/hamar_news/prompts/summarise_system.md`
   with nine rules (draft said eight); 20 task files, not nineteen; the export reminder; Level 1 also
   judged by `check_halt.py` and `check_perturbations.py`; reject rule (017), replay re-cleaning (011)
   and kill switch in the stages; six rows for 011-020 in Table 2. The Level 2 sentence now says run 7
   missed the target, with the final result as TODO.
3. Found its own bug from the step-7b commit (5757f0e): a source comment on the same line as
   `\TODO{Feedback from the demonstration ...` commented out the TODO, and the PDF built anyway
   because the compile did not halt on errors. Fixed; compiles now use `-halt-on-error`.
4. Flagged, not changed: `.claude/settings.json` denies `Edit(/eval/**)` with a leading slash; whether
   that pattern covers `./eval/` depends on how Claude Code resolves it, and should be checked.
5. Page count: main text now ends on page 9 (42 lines); "Use of AI tools" on page 9, References on
   page 10. Over the 7-8 page target; nothing cut.

### Corrected or rejected

- Member A chose to have the agent draft Sections 1 and 2 now and rewrite them later.

---

## 2026-12-01 — Step 8, Section 5 (agent draft) and cuts toward 8 pages

### Prompt (condensed)

Note the settings.json answer in the audit. Draft Section 5 for Member A to rewrite; cut the main text
to 8 pages by shortening Table 2 (one line per change, evidence in Table 5) and the kill-switch
paragraph (condition, mechanism, test, known limit). Do not cut stress-test evidence. Compile with
`-halt-on-error`; report where "Use of AI tools" starts.

### What the agent did

1. Audit: settings.json item added as OK (Member A's check of the docs).
2. Found, while checking the protocol sentence: `eval/check_summaries.py` imports the harness's
   check rules (by design since 05.11), so "eval checks import nothing from harness/" was wrong in the
   Figure 1 caption, the Section 5 protocol and `README.md:72`. Corrected all three; the protocol now
   says which four checks are independent. `eval/` unchanged.
3. Resolved the Trace 2 TODO by running `source_deadlines()` on the injected text: it returns nothing,
   because the cue matches only stand-alone "frist/innen/senest" and the notice says "Uttalefrist".
   The draft's guess (the header deadline) was wrong. Recorded as OPEN in tasks/020.
4. Section 5 drafted: Traces 2-4 updated with the 011/017/018/020 results; Trace 3 and 2 TODOs
   resolved; the Table 5 language row now cites the pytest tests and says no real-model re-run.
   Table 2 cut to one line per change; kill switch cut to four parts; Table 1 rows and the drafts
   tightened.
5. Result: "Use of AI tools" and References start on page 9, after 27 lines of main text. Still over
   8 pages; further cuts proposed to Member A, not made.

## 2026-12-01 — Member A edits Sections 1, 2 and 5, one paragraph at a time

### Prompt (condensed)

For each paragraph: the agent shows it as plain text with the source of each number; Member A replies
with an edited version, "keep" or a change; the agent checks every number, file and claim against the
repo, says what is wrong without rewording, and puts it into main.tex. Report where "Use of AI tools"
starts after each section.

### What the agent did

1. Found and fixed its own bug from ae77691: a source comment on the same line hid the sentence "The
   problem statement is unchanged. What changed is what counts as" in Section 1 from the PDF.
2. Section 1, paragraph 1: Member A's changes put in (footnote date, "the notices are in Norwegian
   only", "9 on 01.12").
3. Paragraph 2 kept. Paragraph 3: Member A's three changes put in after checks (see below).
   Paragraph 4: Member A's Level 2 sentence put in after two corrections. Red marker removed.
4. Merged task/021-llm-judge (ee81f55) with --no-ff on Member A's instruction; prompt-log conflict
   resolved by keeping both sides; pytest 193 passed; pushed.
5. Flagged for Member B in a comment in Section 3: its TODO "whether we use it (decision c, open)"
   must agree with Section 1's "Level 2 is scored by an LLM judge". Section 3 does not call the judge a
   departure from C2.

### Corrected or rejected

- Page check: checked 01.12.2026 by Member A with Claude (web fetch of the Lokaldemokrati page): 9 articles listed ('Viser 1-7 av 9'), no RSS/e-mail/API, a general Language link to /sprak/. The agent in this session did not do the fetch and could not check the
  count against the repo; recorded here, in SPEC.md and as the source comment in main.tex.
- Paragraph 3, checked: "a check seen to fail first" was not true of check_numbers (it passed); a
  withheld file is not "title, dates and link only" and its translated title comes from a model call;
  "no longer left to the model at all" does not hold for deadlines in bullets. Member A rewrote all three.
- The agent wrote that deadline_problems only uses "deadline"/"frist" cues. Wrong: it also takes a date
  directly after by, before, no later than, innen, senest, until, inntil, frem til (check.py:466-471).
  Member A caught it from memory of task 020; tested. Remaining gap: "at the latest on <date>".
- Paragraph 4, checked: "checks each claim against the key and the source" — the verdicts rest on the
  source, the key is context (verify-v1.txt:23); "decided by" a judge — its counts are an upper bound
  (tasks/021:211). Member A rewrote both and the C2 clause.

---

## 2026-12-01 — Task 021: an LLM judge for Level 2 (steps 1 to 4, validation, flag checks)

### Prompt (condensed)

Build task 021, an LLM judge for Level 2 that can be measured against our blind hand scores, in
`judge/` (independent of `harness/` and `eval/`), local `qwen3.5:9b-q4_K_M` through Ollama, versioned
prompts. Decomposed: claims per bullet, then per claim a verdict (supported / contradicted / not in
source), a Norwegian quote and the key field; code checks the quote and counts into the
`blind-scores.csv` columns. Leave numbers, units, dates and names to code. Three samples with a
majority vote. Check the Ollama `format` parameter first. Red tests with a mock model. Develop on
run 7 and `compare-before-fixes`, never on the blind set; measure the time and propose a cheaper
setting if 58 summaries take over 60 minutes. Prepare `judge.run` and `judge.compare`, write
`docs/llm-judge.md`, commit on `task/021-llm-judge`. Stop at each step. Never open `blind-key.json`;
the judge never changes a hand score.

Later the same day: start the blind run before the validation scores are saved, but show nothing
from it; compare with the 10 validation scores, then with the key per model, as an upper bound;
check Llama's 6 deadline/body flags and Qwen's 3 real-verdict flags by hand in check lists; run a
known-error check on the run 7 rows Member B confirmed; record each result; push the branch for the
white paper session to merge.

### What the agent did

1. Read CLAUDE.md, SPEC.md, tasks 006, 009, 015 and the keys. Found that the live repo is
   `~/PycharmProjects/Innlandet-Harness`, not the old checkout in `~/Innlandet-Harness`.
2. Read the Ollama docs (`format`: "json" or a JSON schema; `temperature` and `num_ctx` in `options`;
   `think` at the top level). The docs say nothing on `think` together with `format`, so it tested
   one call on a made-up sentence: it works; 129 s; and a second identical call returned the same
   2118 tokens, so three samples at temperature 0 would measure nothing. Wrote the plan into
   `tasks/021` with three proposed changes and stopped.
3. Step 2: 27 tests first (red: no module), then `judge/quotes.py`, `inputs.py`, `core.py`,
   `model.py` and three prompts; 184 tests green. Added two things not asked for: the key's
   `known_errors` is never shown to the model (it holds the run 7 answers), and a failed JSON answer
   is sent back with the problem (a plain retry at temperature 0 repeats itself). Removed prompt
   examples it had first written that were our own known run 7 errors.
4. Step 3, time on 3 run 7 summaries: one call, think off 59 s per summary (~57 min for 58); think
   on 505 s (the thinking filled the 8192-token context every time); two calls, think off 104 s.
   Six failure modes written down (the first: "Bufdir ranks" marked "not in source" instead of
   "contradicted", score right). Proposed one call, think off; two fixes for false quote errors
   (prompt v2, and `'` = `"` in the quote check) proposed, not made.
5. On instruction, started the judge on all 58 blind summaries in the background with prompts v1
   frozen (`out/judge/manifest.json` records the hashes). The blind copies had no "Saved source"
   line, so the source is now found from the article URL (tested; pre-flight by counts only, 58/58).
   Output goes to files only; no verdict was shown or read.
6. Step 4: `judge.compare` (confusion per column, recall, precision, uncertain, errors the judge
   found that we did not, per model with `--key`) and a `judge.run` end-to-end test, both with the
   mock; `docs/llm-judge.md`. Committed in a separate worktree, so the shared working tree stays on
   `main` for the other session.
7. Blind run finished: 58 of 58, 51 minutes (53 s per summary), no errors; checked by counts only.
8. When asked to compare, found only 3 of the 10 validation rows scored and did not run; ran after
   all 10 were saved, without the key. The hand scores found no error in the 10, so recall could not
   be measured there. The judge flagged 4, precision 0 of 4: 3 false errors from the quote check
   (list markers left out, a 15-character quote, "..."), 1 disagreement the hand score keeps
   ("should" vs. "Vi ønsker").
9. With the key: per-model judge counts over all 58, reported as an upper bound, with the
   quote-check flags shown apart (a new `--details` option in `judge.compare`, test first): Qwen 13 of
   16 flagged summaries only by the quote check, Llama 14 of 18 with a real verdict.
10. Check lists `out/judge/check-llama-6.md` and `check-qwen-3.md` (bullet, judge verdict and quote,
    source with an English translation by the agent, blank mark), recorded as a check of the judge's
    flags, not blind scoring. Member B: Llama 4 of 6 confirmed (Bufdir ranking x2, Ringgata x2), Qwen
    0 of 3. Failure modes 8 (text next to removed names and e-mails judged "not in the source") and
    9 ("not in the source" for a sentence the source has) added; 7 strengthened.
11. Known-error check, prompts v1 unchanged, on the run 7 rows Member B confirmed as "wrong fact"
    (HØP, Tjuvholmen, Ringgata, Tilskudd): 6 of 6 known errors found on the right bullet, 5 of 5 meaning
    errors and the unit error apart, with the caveats (unit out of scope, not fully independent, a
    small set, the field not reliable). 3 extra flags in those summaries, all quote-check failures.
12. Pushed the branch after `git pull --rebase` each time. Once a rebase rewrote already-pushed
    commits and the push was refused; instead of a force-push, put the new commit on top of the
    pushed branch (same files). Moved the old untracked `judge/` copies in the shared tree to
    `out/judge-untracked-old/` (not deleted) and did not merge: the white paper session merges.

### Corrected or rejected

- We rejected three samples as the main measurement: one sample at temperature 0; voting only behind
  a flag, and only if time allows (it does not).
- We asked to also try claims and verdicts in one call; one call was kept because two calls were not
  better (one false error about the responsible body).
- We changed the minimum quote length from 15 to 20, the same as `eval/check_evidence.py`.
- We chose thinking off and recorded it as a known limit.
- We changed our own rule and let the judge run on the blind set before the validation scores were
  saved, on condition that no result is shown until both members' scores are saved.
- We did not build the quote fixes (prompt v2): recorded as future work, designed after seeing the
  validation set, so it would need new validation. Every result uses v1.
- The "should" vs. "Vi ønsker" disagreement: Member B's hand score stands; not changed after seeing
  the judge.
- The known-error check replaced the planned comparison of all of run 7 with two confirmed rows.
- We decided the judge's numbers are reported as an upper bound, and that one of us checks its flags
  by hand; the judge does not replace the hand score.
- Not taken over from us as given: twice the check-list marks were said to be in `out/judge/`, but
  were only in a copy in `~/Downloads` (the agent compared the two and copied the marks in); once
  duplicates were reported in `docs/llm-judge.md`, but none were found in any copy, so nothing was
  changed.

## 2026-12-01 — Merge 49c76da; Level 2 results into the white paper (draft for Member B)

### Prompt (condensed)

Merge task/021-llm-judge again (49c76da) with --no-ff, pytest, push. Update Table 3 (run 7 confirmed by
Member B) and the Level 2 text: Llama 4 confirmed errors in 28 summaries (responsible body twice, kind
of event twice), Qwen 0; and the known-error result from tasks/021. Then the 5-line facts for the
default model decision.

### What the agent did

1. Merged 49c76da (no conflict), pytest 193 passed, pushed (8f1afaf).
2. Filled the Level 2 cells of Tables 3 and 4 as "confirmed errors (judge flags)": Llama 4 (18/28),
   Qwen 0 (16/30); run 7 TODO removed (3/8 rests on one row Member B did not confirm, Veltvegen).
   Section 3 judge paragraph and the abstract sentence written as drafts marked for rewriting; the
   "three examples" TODO kept for Member B.

### Corrected or rejected

- "Qwen 0" is written as "no deadline/body flag with a real verdict": none of Qwen's 16 flags, and
  none of Llama's 12 other flags, was checked by a person.
- The known-error recall check has no result in tasks/021 (its status line says it could not run
  before the run 7 rows were ticked). Left as a TODO in Section 3, not run by the agent.
- Main text grew: "Use of AI tools" now starts at the top of page 10.

## 2026-12-01 — Default model switched to Qwen (decision a, final)

### Prompt (condensed)

Switch the default to qwen3.5:9b-q4_K_M; keep llama3.2:3b in config.model-small.json; update README,
SPEC.md and tasks/015 with the five facts and the caveat that the judge scored the after-018 code.
pytest and mock checks; merge task/021 again; put the decision into the Level 2 text and Table 4,
marked as a draft for Member B in Section 3.

### What the agent did

1. config.json = config.model-large.json (Qwen, think false); config.model-small.json = the old
   config.json; scripts/compare_models.sh runs the small arm from config.model-small.json, so the
   comparison does not change with the default. README (requirements, ollama pull, config table),
   SPEC.md and tasks/015 updated. Commit 1aecd4d.
2. pytest 193 passed. Mock checks on fresh out/check-0112: check_summaries 10/10 PASS,
   check_numbers PASS, --mock-bad exit 3 with check_withheld PASS and check_halt PASS,
   scripts/check.sh --offline PASS. check_perturbations FAIL: 2 lines, the lower-case "ola berg"
   (accepted leak, CLAUDE.md); the same 2 lines with config.model-small.json, so not caused by the switch.
3. task/021-llm-judge has nothing after 49c76da, which was already merged (8f1afaf).
4. Table 4 already had Llama 4 (18/28), Qwen 0 (16/30). Section 2 "Default model" paragraph updated
   (Member A's section, edits pending); Section 3 decision paragraph drafted for Member B.

### Corrected or rejected

- Not changed: harness/hamar_news/config.py DEFAULTS still say llama3.2:3b (used only when config.json
  has no "model"); README says so. scripts/stress.sh (Member B) copies config.json, so stress runs now
  use Qwen. Appendix B still shows a Llama run.

## 2026-12-01 — Member A edits Section 2; size of the big cuts measured

### What the agent did

1. Section 2 edited paragraph by paragraph and checked; red marker removed. Four cuts accepted
   (context/input numbers, "no tools", the --replay sentence, the last Table 2 row; Default model to
   one sentence). The four line-level cuts did not move "Use of AI tools" (floats set the breaks).
2. TODO in Section 3 for Member B: Qwen's 3 real-verdict flags (out/judge/check-qwen-3.md).
3. Measured the big cuts by compiling copies: base page 10 + 6 lines (~60 lines over 8 pages); Table 2
   to an appendix ~26 lines; Table 1 to an appendix ~20; both ~43; all five traces removed ~58 (upper
   bound for condensing them).

### Corrected or rejected

- Paragraph 1: "after every model call and every pass" was only half right (withheld limit after a
  pass). Paragraph 2: case numbers are not copied into bullets (rule 2). Paragraph 3: compare_models.sh
  runs four checks, not check_halt. Paragraph 4: "500 million (run 6)" was where the check worked, not
  why it was built; "most failures on attempt 1" was "8 of 9 needed a second attempt"; the 009 reason
  was found in docs/c2-feedback-plan.md:53-54 (a fallback, said of 008, 010 and 011 only).

## 2026-12-01 — Member A edits Section 5; Table 2 to Appendix D; judge results in Section 3

### What the agent did

1. Cut 1 (Member A's choice): Table 2 moved to Appendix D with a pointer; cut 2 (Table 1) rejected
   by Member A. Page-limit notes for Member B: Section 3 "save about 10 lines", Section 6 "at most
   half a page".
2. Section 5: protocol sentence rewritten by Member A, independence sentence cut (in the Figure 1
   caption). Traces 1-5 condensed one by one, each keeping where the fault entered, how it passed and
   where it was stopped; numbers left to Table 5 (listed in a comment under each trace). Red marker
   removed; the demo-feedback TODO stays.
3. Merged task/021 a89f082 (Qwen check 0 of 3; known-error check 6 of 6), pytest 193, pushed. Drafts
   for Member B in Section 3: Qwen's 0 of 3 vs Llama's 4 of 6 (not like-for-like), and the recall result
   with its two caveats.

### Corrected or rejected

- Trace 1: "keeps title, dates and link" became "what code writes (the original title, ...)", not
  "titles": the translated title is a model call (Section 1).
- Trace 2: the old cue list for task 020 was too narrow; "one of three Llama runs kept 2030" is true of
  the task 020 runs, not the final comparison (retry removed it 3/3), so the sentence names task 020.
- Trace 4: Llama's 8, 10, 9 are from before the fixes; said so.
- Page: line-level cuts move "Use of AI tools" little, because floats set the page breaks.


## 2026-12-01 — Member A's four TODOs; corrections table in Appendix A

- Section 1 points to Section 3 and Table 4 for Level 2; abstract: repairs from Table 5's repair
  column and the judge's recall 6 of 6 / 4 confirmed Llama errors / 0 of Qwen's 3 flags; Section 5
  demonstration paragraph approved; Meeting 8 says the text was "edited and checked paragraph by
  paragraph". All wording Member A's, checked by the agent.
- Appendix A: the 13 corrections of 01.12 as a table, ordered by weight, each row checked against this
  log. Caught by, as Member A specified: row "deadline cues" is "Member A, prompted by Claude in the
  app" (the entry above says "from memory of task 020"; Member A's account is the exact one); rows
  where the wording came from Member A's suggestion (withheld file, "one of three Llama runs", the judge
  sentence) are "the agent, checking wording suggested by Member A with Claude in the app".
- Moving Table 2 to Appendix D renumbered the tables: history is now Table 2, comparison 3, stress 4,
  corrections 5, changes since C2 6. All references in the text use \ref.

## 2026-12-02 — Hidden Trace 5 sentence; corrections table row 13

- Member A found that "It was stopped by withholding," in Trace 5 was at the end of a % comment line,
  so hidden: the agent's bug from ff7e4c7 (comment lines inserted mid-sentence), the second of its
  kind after the Section 1 sentence on 01.12. Moved out; the whole file searched (comment lines followed
  by a continuing sentence, LaTeX markup inside comments, inline comments): nothing else hidden.
  -halt-on-error does not catch this kind of bug; only reading the PDF or the search does.
- Row 13 of the corrections table now covers both (Section 1, Trace 5; 01.12-02.12).
- Corrected: the agent reported the stale .git/index.lock (00:14) as left by its own pull. Member A:
  it came from an interrupted git pull run in this folder from Claude in the app.


## 2026-12-02 — Section 3 finished by Member A with the agent (Member B not available)

- Plan change 15:58: Member A finishes Sections 3, 4 and 6; Member B's 5f36ca9 (Test set, Checking
  procedure, judge paragraph) kept as written, except one typo fixed on Member A's instruction
  ("in all in deadlines" -> "on the deadline and responsible body in all 10").
- The agent edited and cut the rest of Section 3 (about 25 lines): Qwen-before-the-fixes reduced to a
  pointer to Trace 4; "What the Level 2 errors are" merged into "History"; three examples where the
  models differ (chosen by the agent: HØP unit, Bufdir ranks, Ringgata open office day), read in all six
  live runs after task 018; Qwen's 3 flags and the decision in 5 lines; the confirmed model error in 3.
- Found while reading the examples: Qwen run 2 (`j52ttv5k`) wrote "go directly to Bufdir for ranking";
  the judge (the same model) marked it supported. Shown side by side with the source; Member A
  confirmed it as an error. Recorded as judge failure mode 10 (self-preference risk) in tasks/021 and
  docs/llm-judge.md; the decision paragraph says so instead of "none in 30 from Qwen".

## 2026-12-02 — Section 4 by Member A with the agent; the lecturer's answer

- robots.txt: Member A's draft said "the coding agent never fetches the site"; corrected, because the
  agent fetched the listing on 01.12 for the page count (SPEC.md). "We have asked the lecturer" had no
  record; Member A gave a choice, and the agent chose "we did not ask the lecturer about it", the only
  record being "to be asked of the lecturer" (03.11).
- Kill switch rewritten; abandonment criterion chosen by the agent (fallback = how a withheld notice is
  exported now; nearest case: the grant call, failure mode 10). Hosted model: one line. About 2 lines cut.
- `\texttt{--x}` rendered as an en dash in 5 places; now `-{}-`.
- The lecturer answered on Canvas (02.12): comments at the demo were general; advice "observe your
  project from the stranger's viewpoint". Added to Section 5, Appendix C (Meeting 7), Meeting 7.md and
  demo-feedback-week47.md.

## 2026-12-02 — Section 6 by Member A with the agent; final checks

- Division of work, as it happened: Member B rewrote Section 3's Test set and Checking procedure;
  Member A edited the rest of Sections 3, 4 and 6 on 02.12 (with the agent, paragraph by paragraph,
  each section shown whole before commit). Recorded in Meeting 8 and Appendix C.
- Section 6: "Every Level 2 error was found by a person" corrected: errors were found by the agent, the
  judge and by reading the summaries, and confirmed or accepted by us. Example of our own: the Qwen error
  the judge (same model) marked supported (failure mode 10). Cut to under half a page.
- Page-limit TODO removed.
- Name search 02.12 (agent): no surname in tracked files or PDFs; Member B's first name was still in a
  branch name quoted in docs/name-removal.md, tasks/013, docs/prompt-log.md (added 01.12, after the
  audit) and in Member B's quoted 22.10 prompt, which the 01.12 audit had missed. On Member A's
  instruction: "Member B's branch" and "prompt_log_[Member B].txt"; the branch on origin and git
  metadata are kept. The audit line above no longer quotes the names.
- DRAFT comments in main.tex replaced by one header comment; Meeting 8: Appendices A and C by Member A.
- STEP 9 note (Member A): check_perturbations failing only on the accepted lower-case "ola berg" is
  expected and not a blocker.


## 2026-12-02 — "Use of AI tools" moved into the appendix

- Member A asked whether "Use of AI tools" was after `\appendix`: it was not (main text, after
  Section 6, before the references). Moved unchanged to be the first item after `\appendix`.
- Page count now: main text ends on page 8; Use of AI tools is the first appendix item (page 10,
  after the references on page 9). Section 6 ends on page 8, line 50.
- From now on, and in the STEP 9 check, the page limit is measured by where Section 6 ends, not by
  where "Use of AI tools" starts. Earlier entries that give the page of "Use of AI tools" describe the
  layout at that time, when it followed Section 6 directly.

## 2026-12-02 — Appendix E (Level 1 against Level 2)

- Member A asked for a pgfplots figure from Table 2 (runs 3, 4, E2, 7); every number checked against
  Table 2 before drawing. Caption checked against Tables 1-3: "Level 1 rose with each repair" was wrong
  (E2 -> 7: 9/10 -> 8/10), shown before commit; Member A replaced it and added that one run 7 row
  (Veltvegen) was not confirmed. The Section 3 sentence "Every repair raised the share ..." had the same
  error and was cut, which also kept Section 6 on page 8 with the "(Appendix E)" reference.
- Appendix D heading kept with its table (`\clearpage`); eight source comments still used the old
  table numbers (Table 5 for the stress table, now Table 4; "Tables 3-5" now 2-4).

## 2026-12-02 — Reference list

- On Member A's instruction: Anthropic post credited to its authors (Schluntz and Zhang), Zheng et al.
  title case and arXiv id, Qwen3.5 blog post with the model card. "(NER trained on NorNE)" kept:
  verified in the installed nb_core_news_md 3.8.0 meta.json (sources: NorNE, commit bd311de5).
- Agent's own addition, approved: the Schluntz and Zhang entry moved to keep the list alphabetical.
- Every bibitem cited once; every citation resolves; no "?" in the PDF.

## 2026-12-02 — Rewrite of the abstract and paragraphs in Sections 1, 2, 4, 5 and 6

(The commit message of 1d31cbc says 'Member A's rewrite'; this entry is the accurate account.)

- Member A asked Claude in the desktop app to find the paragraphs that read as agent text and to
  explain why. Claude in the app drafted new texts; Member A chose which paragraphs to change, reviewed
  and approved each text and the cuts, and left Member B's Test set and Checking procedure as they
  were. The coding agent checked each text against the repo first and stopped where a claim did not
  hold:
  - "the coding agent never runs the harness against the site": false (03.11 --once --mock, 01.12
    live audit run; --mock still fetches). The committed "does not run the harness" was wrong too.
  - Level 1 "only if ... the planted faults pass": check_perturbations fails in every run (ola berg;
    in real runs also the injected 2030 in attempts/); now "apart from ... (Table 4)".
  - "every six hours ... with no one watching": no record of the prod loop running unattended.
  - abstract: "sent back with the failing sentence quoted" (the name check quotes nothing);
    "every fault ... repaired or listed in Table 4 as open" (not every known limit is in Table 4).
  - "each task file's check we saw fail first" (008 passed before repair; corrections table row 5);
    "could not change the checks" (only Edit is denied, not shell commands).
  - "writes only to the output directory" (--language/--model save config.json; export writes app data).
  - "changes to the checks are ours" vs Use of AI tools (agents wrote the evaluation scripts): now
    "need our approval".
- Nine drafted claims (the seven points above) were rejected or corrected this way before commit.
- Page: fitted with Member A's pre-approved cuts; Section 6 ends on page 8, line 50.

## 2026-12-02 — Level 2 outcome against the C2 target; Figure 1 labels

- Member A asked Claude in the desktop app to assess the paper against the grading criteria (project
  brief, Section 4). It found that the paper never says whether either model meets the C2 Level 2
  target, and three inconsistencies: who found the Qwen grant-call error, Figure 1's 'quote sentence'
  (the name check quotes nothing) and 'runs every 6 h without a person'.
- The agent checked each fix: the Bufdir error is a responsible-body error under our key (Member B
  confirmed Llama's identical error as one); the C2 target is per run, so 'neither model passes Level 2'
  became 'in all three runs' (Qwen fails only in run 2). '15 rules' now and 'thirteen checks' at run 7
  are both right (unit_changed and deadline_matches_source added 30.11).
- Committed as 30d2e47; Section 6 ends on page 8.

## 2026-12-02/03 — An unattended night run (Appendix F)

- Claude in the desktop app proposed the run, to replace "our reported runs are single passes or
  replays" with evidence, and wrote the prompt for finishing it. Member A started it (02.12 20:20:48,
  commit fb9d562, qwen3.5:9b-q4_K_M, profile prod, 21600 s) and approved the result.
- The coding agent waited for pass 3 ("Run complete" 03.12 08:25:05), stopped the loop with
  kill -TERM 84022 at 08:28:56 (84022 and 84024 confirmed gone; stop time in RUN-NOTES.md), and ran
  check_summaries (9/9 PASS), check_numbers, check_withheld (0 withheld) and check_halt (19 calls, no
  limit crossed): all PASS. No WARNING/ERROR/traceback, no HALT.json. Nothing was re-run or changed.
- Passes: 9 found / 9 new / 19 model calls; then 9 found / 0 new / 0 calls twice. Live retry: the budget
  plan failed attempt 1 on "startlån", attempt 2 passed. Two titles named people and were anonymised.
  Three notices are not in the 05.11 test set: Level 1 only, no Level 2 claim (no answer key).
- Personal names: the harness's first-name list over every stored file hit only "Hans" (his) and
  "Finn" (find); find_person_names only "Hamar Prize". out/ is git-ignored (like out/compare), so the
  run directory is not committed; the run.log excerpt is in report/final/night-log.txt.
- Section 2 now says "one unattended night (02.-03.12, Appendix F) ran three passes without an error or
  a halt". Section 6 still ends on page 8.
