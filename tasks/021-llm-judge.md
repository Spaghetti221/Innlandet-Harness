# Task 021: An LLM judge for Level 2, measured against the blind hand scores

> Status: **in progress** (Member A). Plan approved 01.12 with changes (see *Decisions*).
> Brief 3.1 allows an LLM judge "provided the judging prompt and its known failure modes are
> documented". SPEC.md (Level 2): "An LLM judge is planned on top, measured against the hand scores".

## Goal

A judge that scores each summary on Level 2 the way we do by hand, in the same columns as
`blind-scores.csv`, so its agreement with our blind hand scores can be measured. It does not
give one overall verdict: it splits each bullet into claims, checks each claim against the
Norwegian source with a quote, and code checks the quote and does the counting.

## Context

- Level 2 (SPEC.md): a summary passes if every statement about responsible body, what, where,
  what residents can do, deadline and case number is supported by the key and none contradicts it.
  Exam target: no unsupported statement about deadline or responsible body; at most one summary
  in ten with any other unsupported statement.
- Answer keys: `eval/keys/<slug>.json` (task 006), confirmed by both members.
- Hand scores: blind, `out/compare-after-018/blind-scores.csv` (in progress, not touched by this task),
  columns `blind_id, article, level2_pass, unsupported_deadline_or_body, unsupported_other, notes`.
- Task 009: the harness already checks that an evidence quote is in the source; that check cannot
  see whether the English bullet says what the quote says. That gap is what this judge is for.
- Code already checks numbers (008), units (019), the deadline date (020), dates and names (Level 1, NER).
  The judge is for meaning only: who does what, what kind of event, what residents can do.

## Design

- `judge/`: imports nothing from `harness/` or `eval/` (independent, like `eval/`). The quote
  normalisation is written again in `judge/` (the same rules as `eval/_run.py:norm`) for that reason.
- Prompts as versioned files in `judge/prompts/` (`one-call-v1.txt`, `claims-v1.txt`,
  `verify-v1.txt`). The prompt file name is written into every output row.
- Model: `qwen3.5:9b-q4_K_M` via local Ollama `/api/chat`, `options: {temperature: 0, num_ctx: 8192}`,
  `stream: false`, `think` on or off (measured in step 3). Nothing leaves the machine; no key.
- Structured output: `format` = a JSON schema object (Ollama docs, checked 01.12:
  docs.ollama.com/api/chat "Can be `json` or a JSON schema"; docs.ollama.com/capabilities/structured-outputs
  also advises putting the schema in the prompt, which the prompts do). The docs say nothing about
  `think` together with `format`; tested on Ollama 0.40.11: it works (thinking in
  `message.thinking`, JSON in `message.content`).
- Input per summary: its bullets, the source (`title`, `lead`, `body` from the saved source JSON),
  and the key `eval/keys/<slug>.json` (read-only) when there is one.
- The key is given to the model without `status`, `confirmed_by` and `known_errors`:
  `known_errors` describes the errors of earlier runs (for example "run 7: property tax given as
  4 %") and would hand the judge the answer on the development set.
- **Main mode, one call per summary** (`--mode one`): the model lists each bullet's separate
  claims and, for each claim, `field`, `verdict` and `quote`, in one JSON answer
  `{"claims": [{"bullet": 1, "claim": "...", "field": "...", "verdict": "...", "quote": "..."}]}`.
  `field` in {responsible, what, where, residents_can, deadline, case_number, other};
  `verdict` in {supported, contradicted, not_in_source}.
- **Two-call mode** (`--mode two`), kept for comparison: stage A lists the claims
  (`{"claims": [{"bullet": 1, "claim": "..."}]}`), stage B checks all claims of the summary in one
  call (`{"verdicts": [{"id": 1, "field": "...", "verdict": "...", "quote": "..."}]}`). Kept only if
  one call is clearly worse on the development set.
- Both prompts tell the model to treat numbers, units, dates and names as correct (code checks them)
  and to judge meaning only.
- Code check of the answer: valid JSON matching the schema, every bullet has at least one claim,
  bullet and claim numbers in range. A failure is sent back to the model with the problem (a plain
  retry at temperature 0 would give the same answer), at most 2 retries; then `uncertain`.
- Code check of the quote: normalised (Unicode NFC, quotes, dashes, whitespace, case), **at least
  20 characters** (the same as `eval/check_evidence.py`), a substring of the normalised title, lead
  and body (each searched on its own). `supported` with an invalid quote becomes
  `unsupported_no_quote`. `contradicted` and `not_in_source` count as unsupported whatever the
  quote is; an invalid quote is noted.
- **Main measurement: one sample at temperature 0.** `uncertain` then comes only from an answer that
  still fails the JSON check after 2 retries. (A failed quote check is not uncertain: it makes the
  claim unsupported.)
- **Voting, optional** (`--votes 3`, needs `--mode two`): stage A once, stage B three times, at
  temperature 0 and then at 0.7 with seeds 1 and 2. Majority over the final verdict (supported,
  contradicted, not_in_source, unsupported_no_quote); no verdict with 2 of 3 = `uncertain`. It needs
  two-call mode: in one call the claims themselves change between samples and cannot be lined up.
- Aggregation per summary: unsupported claims with field `responsible` or `deadline` are counted in
  `unsupported_deadline_or_body`, all others in `unsupported_other` (claim counts; the comparison
  treats any count above 0 as "has an error"). `level2_pass = 1` only if both are 0 and nothing is
  uncertain; `judge_uncertain = 1` if anything is. `notes`: each unsupported or uncertain claim with
  its verdict and quote.
- A withheld summary (no bullets) is not judged; its row says `withheld` in notes and the score
  columns are empty, as in the hand scoring.

## Decisions (01.12, Member A)

1. Main measurement: one run per summary at temperature 0. Voting (run 1 at temperature 0, runs 2
   and 3 at 0.7 with fixed seeds) only behind a flag, used only if the step 3 time measurement
   leaves room. Why: tested 01.12, the same call at temperature 0 gave the identical 2118 tokens
   twice, so three samples at 0 measure nothing; and voting costs three times the time.
2. All claims of a summary in one stage B call. Also try stage A and B in one call; keep two calls
   only if one call is clearly worse on the dev set. Why: one claim per call took 129 s with
   thinking on (2118 tokens at 16 tokens/s), about 50 hours for 58 summaries. Thinking on vs. off is
   measured; if off is needed to fit 60 minutes for 58 summaries, off is used and recorded as a
   known limit.
3. Minimum quote length 20, the same as `eval/check_evidence.py`.
4. Step 3 reference: only the two run 7 rows confirmed through the keys (below). The real
   measurement is against the blind hand scores.

## Constraints

- Do not edit `eval/`, `harness/` or `report/`. Never open any `blind-key.json`. Do not touch
  `out/compare-after-018/` until both members say the hand scoring is done.
- The judge's output never changes a hand score. Errors the judge finds that we missed are
  listed separately; we decide whether to report them.
- Tests use a mock model; `python -m pytest` stays offline.
- No push until told; then `git pull --rebase` first.

## Development data (not the blind set)

`out/run7` (llama3.2:3b, 8 shown summaries) and `out/compare-before-fixes/{small-1,large-1}`.
Reference for run7: `docs/level2-run7.md`. **None of its rows is ticked as confirmed by a member.**
The confirmed keys (`eval/keys/*.json`, `known_errors`) repeat two run7 errors: HØP (4 % vs.
4 promille) and the rental notice ("required" vs. "would like"). Only those two are used as a
reference (decision 4).

## Acceptance

- Red-then-green tests with a mock model: quote found / not found / too short; majority vote and
  the uncertain case; unparseable JSON after 2 retries; aggregation to the three columns; a claim
  about the responsible body counts in `unsupported_deadline_or_body`. `python -m pytest` green.
- Step 3: time per summary on 3 summaries, an estimate for 58; run7 compared with the two
  confirmed rows; every disagreement shown with claim, judge quote and source sentence; each prompt
  change written below with its reason.
- `python -m judge.run --blind <dir> --out <file>` writes `judge-scores.csv`;
  `python -m judge.compare --hand <csv> --judge <csv> [--key <json>]` prints confusion tables per
  column, recall on hand-found errors, precision of judge-found errors, number uncertain, and per
  model when the key is given. Both tested with the mock.
- `docs/llm-judge.md`: prompts (links), design, and "Known failure modes" (from the real run).
- Committed on `task/021-llm-judge`; not pushed.

## Step 3: time measurement (01.12, run 7, 3 summaries, prompts v1)

Summaries: `har-du-en-bolig-a-leie-ut`, `tilskudd-til-inkludering-av-barn-og-unge-2027`,
`handlings-og-okonomiplan-2027-2030-hop-vedtatt` (the two rows confirmed through the keys, and the
"Bufdir ranks" case). Raw output: `out/judge-dev/time-*.jsonl` (git-ignored).

| Setting | Rental | Grant | HØP | Mean | Model calls | 58 summaries |
|---|---|---|---|---|---|---|
| one call, think off | 49 s | 60 s | 69 s | 59 s | 1 each | ~57 min |
| one call, think on | 505 s | 516 s | 493 s | 505 s | 2 each (first cut off) | ~8 h |
| two calls, think off | 121 s | 87 s | 103 s | 104 s | 2-3 | ~1 h 40 min |
| two calls, think on | not run (think on already ~8 h) | | | | | |

- Think on: in all three, the first answer was cut off (`done_reason: length`): the thinking (about
  26,000 characters) filled the 8192-token context before the JSON was finished; the retry worked.
- Voting (`--votes 3`, two calls): stage A + 3 x stage B is about 3-4 minutes per summary with think
  off, about 3.5 hours for 58. No room.

**Chosen setting (Member A, 01.12): one call per summary, think off, one sample, temperature 0**
(`--mode one --votes 1 --think off`). Why:
- Time: think on (~8 h) and two calls (~1 h 40 min) do not fit 60 minutes for 58 summaries;
  one call with think off does (~57 min). Voting (~3.5 h) does not fit either.
- Two calls were not better on the dev set: on these 3 summaries one call found exactly the errors
  in the confirmed rows and the "Bufdir ranks" case; two calls added a false error in
  `unsupported_deadline_or_body` (failure mode 6) and three false `unsupported_no_quote`.
- **Known limit: thinking off.** With think on the judge followed the "do not judge units" rule
  (HØP) and was stricter on "must" vs. "would like"; we cannot afford it. The judge's reasoning is
  therefore not available to inspect, only its claim, verdict and quote.

## Blind run (started 01.12 on Member A's instruction, before the validation scores were saved)

- `out/compare-after-018/blind` (58 summaries, 10 articles, all with a key) to
  `out/judge/judge-scores.csv`, with the chosen setting and **prompts v1, frozen**: no prompt is
  edited while it runs. `out/judge/manifest.json` has the command, model and the sha256 of every
  judge file and prompt. Results are not looked at until both members' validation scores
  (`validation-ids.txt`) are saved.
- Finished 01.12 at 11:03, exit 0, no errors: 58 rows (all 10 validation ids present), 51 minutes of
  model time (53 s per summary). Results not looked at.
- The blind copies have no "Saved source" line, so `judge/inputs.py` takes the slug from the
  "Original article" URL (an anonymised article: by its original title); tested. Pre-flight
  (counts only): 58 of 58 sources found; the source of each article is identical in every run.
- Consequence: any prompt change from the run 7 development (for example the quote fixes proposed
  under failure mode 2) is **not** in the blind result. A later prompt version would need a new run
  on the blind set, and must be fixed before its results are seen.

## Known-error check for recall (added 01.12, Member A)

After the validation comparison, and only when Member B has confirmed the run 7 verdicts in
`docs/level2-run7.md`: run the judge with **prompts v1, unchanged** (the same setting as the blind
run) on the shown run 7 summaries whose **confirmed** verdict is "wrong fact", and report how many of
those known errors it finds, with the bullet and the judge's quote.

- **Replaces** the step 3 comparison of all of run 7 with the two confirmed rows (Member A, 01.12).
- Status 01.12: no row in `docs/level2-run7.md` is ticked yet, so the check cannot run.
- Rows in the draft with "wrong fact(s)": #1 HØP, #4 Tjuvholmen, #6 Ringgata, #7 Tilskudd. #2 (rental
  notice) is "small error", not "wrong fact", so it is left out unless the confirmed verdict says so.
- Counted as found: the judge marks the bullet that holds the known error as unsupported
  (`contradicted`, `not_in_source` or `unsupported_no_quote`). Another bullet flagged in the same
  summary does not count as finding it.
- Read with care, written next to the result:
  - The #1 HØP error is a unit (4 % vs. 4 promille), which the judge is told to leave to code
    (task 019). It is reported, but separately from the meaning errors.
  - Not fully independent: HØP and Tilskudd were among the 3 step 3 timing summaries, and v1 was
    written by someone who knew the run 7 errors (the examples copied from them were removed before
    any run, see the prompt-log entry). v1 was not changed after any judge result was seen.

### Known-error check: result

Result (01.12, prompts v1 unchanged, same setting as the blind run; `out/judge/known-errors.jsonl`).
Confirmed "wrong fact" rows in `docs/level2-run7.md` (Member B, 9b32cfc): #1 HØP, #4 Tjuvholmen,
#6 Ringgata, #7 Tilskudd; #2 stays "small error" and is left out. **The judge found 6 of 6 known
errors on the bullet that holds them: 5 of 5 meaning errors, and the unit error reported apart.**

| | Known error (summary bullet) | Judge | Judge's quote (in the source) |
|---|---|---|---|
| E2 | Tjuvholmen B3 "rectify the existing pumping station" | contradicted (`what`) | "Den eksisterende pumpestasjonen vil bli sanert og tilbakeført, som del av parkområdet." |
| E3 | Tjuvholmen B5 "comments will be presented at an open meeting" | contradicted (`what`) | "Planforslaget blir presentert i et åpent møte 26. oktober klokka 19.00 i Hamar rådhus." |
| E4 | Ringgata B2 "public consultation … starts on November 10" | contradicted (`where`), one claim with E5 | "Innlandet fylkeskommune inviterer til åpen kontordag tirsdag 10. november fra klokken 14.00 til 18.00 på fylkeshuset på Hamar." |
| E5 | Ringgata B2 "at the Hamar town hall" | the same claim as E4 | as E4 |
| E6 | Tilskudd B5 "Bufdir will review and rank applications" | contradicted (`responsible`) | "Søknadene går direkte til Bufdir, deretter skal Hamar kommune rangere søknadene før de behandles på nyåret." |
| E1, unit | HØP B3 "4% … 5.7%" | contradicted (`what`) | "Skattesatsen for bolig- og fritidseiendommer videreføres med 4 promille og for næringseiendommer 5,7 promille." |

- Extra flags in the same 4 summaries: 3, all `unsupported_no_quote` from quotes glued across a heading
  or shortened with "..." (failure mode 2): HØP B3 (Hamarlånet, 30 refugees), Ringgata B5 and B6.
- HØP and Tilskudd gave the same verdicts as in the step 3 timing run (temperature 0 is deterministic).
- **Caveats:** (1) E1 is a unit, which the judge is told to leave to code (task 019), so it is reported
  apart from the meaning errors. (2) Not fully independent: HØP and Tilskudd were among the 3 step 3
  timing summaries, and v1 was written by someone who knew the run 7 errors (the examples copied from
  them were removed before any run; v1 was not changed after any result, same sha256 as the blind run).
  (3) A small set: 6 errors in 4 summaries. (4) The flag is right but the field is not reliable: E4/E5
  went under `where`, the confirmed blind Ringgata flags under `deadline`; the error is the kind of
  event. So the judge's column split is less trustworthy than its flags.

## Results (01.12, prompts v1)

Validation set (10 summaries, hand-scored blind by both members, 5 each; compared without the key):

| Column | Agree | Judge error, hand ok | Hand error, judge ok |
|---|---|---|---|
| level2_pass | 6 | 4 | 0 |
| unsupported_deadline_or_body | 10 | 0 | 0 |
| unsupported_other | 6 | 4 | 0 |

- **Recall cannot be measured on the validation set**: the hand scores found no error in the 10.
  Recall rests on the known-error check (run 7, confirmed rows).
- Precision of judge-found errors: 0 of 4. Uncertain: 0.
- Of the 4 judge flags, 3 are false errors from the quote check (failure mode 2: list markers left
  out twice, a 15-character quote, a quote shortened with "..."); 1 is a disagreement the hand score
  keeps (failure mode 7).

All 58 blind summaries, per model (after the key was opened, 01.12, with both hand score sets complete).
**These are the judge's counts, an upper bound on errors**: on the validation set 4 of 10 flags were
false alarms, 3 of them from the quote check.

| Model | Summaries | Flagged (level2_pass 0) | Flagged only by `unsupported_no_quote` | Flagged with a contradicted / not_in_source claim | Deadline/body flagged | Deadline/body without no-quote | Uncertain |
|---|---|---|---|---|---|---|---|
| `llama3.2:3b` | 28 | 18 | 4 | 14 | 6 | 6 | 0 |
| `qwen3.5:9b-q4_K_M` | 30 | 16 | 13 | 3 | 2 | 0 | 0 |

- For Qwen, most flags come from the quote check alone (13 of 16), and both of its deadline/body
  flags are quote-check failures; for Llama most flags carry a real contradicted or not_in_source
  verdict (14 of 18), including all 6 deadline/body flags. None of these is checked by a person.
- No hand score was changed. Output: `out/judge/compare-validation.txt`, `out/judge/compare-key.txt`.

**Check of the judge's flags (not blind scoring), 01.12.** Llama's 6 deadline/body flags with a real
verdict (not `unsupported_no_quote`) are listed in `out/judge/check-llama-6.md` (git-ignored): bullet,
judge verdict and quote, Norwegian source passage with an English translation by the coding agent,
and the key. One of us marks each "confirmed" or "not confirmed". The model and the judge's verdict
are known to the reader, so this measures how many judge flags hold up, not the summaries' Level 2
score; it does not change any hand score.

Result (Member B, 01.12): **4 of 6 judge flags confirmed**: the Bufdir ranking (`5b5c0n03`,
`8e1xbv8n`: "Bufdir will review and rank applications", source "deretter skal Hamar kommune rangere
søknadene") and the Ringgata consultation start (`7bgpjlzb`, `94s2nceg`: "The public consultation
for the plan starts on November 10th", source: an open office day on 10 November). **2 not confirmed**:
the contact-person bullets (`6d2oszws`, `qttgpsyp`), where the source lists the contact persons with
names and e-mail addresses removed and the judge said `not_in_source` (failure mode 8). The judge
filed the Ringgata flags under `deadline`; the deadline in those bullets (18 November) is right, the
error is the kind of event. No score was changed. Marked list: `out/judge/check-llama-6.md`.

**The same check for Qwen, for a fair comparison (01.12).** `out/judge/check-qwen-3.md` (git-ignored)
lists Qwen's 3 summaries with a real-verdict flag (`contradicted` or `not_in_source`, not
`unsupported_no_quote`), one entry per flag, in the same format. Qwen had no such flag on the deadline
or the responsible body, so the list takes flags in any field; the Llama list took only deadline/body
flags. One of the 3 (`bs5sqvc7`) is a validation summary; its hand score stands.

Result (Member B, 01.12): **0 of 3 Qwen judge flags confirmed.** `bs5sqvc7` and `yypci9nt` (rental
notice): "the landlord should sign a lease directly with the refugee" marked contradicted against "Vi
ønsker at du som utleier inngår leieavtale direkte med flyktningen"; not confirmed, "should" is an
edge case, a strong encouragement rather than a requirement (failure mode 7). `s3hg6v54` (Science
Park): "All comments received during the public consultation period were evaluated before …" marked
`not_in_source` with no quote, although the source says "Saken har vært på høring, og alle innspill
har blitt vurdert før sakene ble sluttbehandlet i kommunestyret 26. november 2025"; not confirmed
(failure mode 9). Marked list: `out/judge/check-qwen-3.md`. No score was changed.

Comparison: Llama 4 of 6 confirmed (deadline/body flags only), Qwen 0 of 3 (flags in any field; Qwen
had no real-verdict deadline/body flag). The selections differ and Llama's real-verdict flags in other
fields were not checked, so this is not a like-for-like precision figure. With the quote-check flags
(13 of Qwen's 16 flagged summaries), it supports one reading: most of Qwen's judge flags are false,
while Llama's deadline/body flags mostly hold up.

## Prompt changes (step 3)

None: v1 was used for every result. See *Future work* for the quote-check fix.

## Known failure modes

1. **Category wrong, score right.** Test call 01.12: source "Kommunen rangerer søknadene før de
   sendes til Bufdir", claim "Bufdir ranks the applications": the judge said `not_in_source` with
   the right quote, where `contradicted` is correct. Both count as unsupported, so the score is
   right, but the judge mixes up "contradicted" and "not in source".
2. **A quote glued together or shortened, so a true claim fails the quote check.** HØP, one call,
   think off: the quote joins two real sentences across the subheading "Bosetting av flyktninger".
   Grant notice, two calls: quotes shortened with "...". Grant, think on: `'` instead of the
   source's `"`. In each case the claim is true, but the quote is not in the source word for word, so
   code makes it `unsupported_no_quote`: a false error caused by the code check. Blind validation set: the model **left out the `- ` list markers** when it
   quoted a bulleted list as one passage (`km7figyj`, `vy9ox1on`), a quote of 15 characters
   ("i Hamar rådhus.", `s60mi196`), and a quote shortened with "..." whose two parts are both in the
   source (`s60mi196`). 3 of the 4 validation flags.
3. **Judges units although told not to.** HØP, think off (both modes): "4% … 5.7%" marked
   contradicted against "4 promille … 5,7 promille". Right in fact, and it agrees with the hand
   score, but units are task 019's job; with think on the judge left it alone, as instructed.
4. **Stricter than our hand draft.** Rental notice, think on: "must be for a minimum of 3 years" is
   marked contradicted against "Hamar kommune ønsker at husleieavtalen inngås for minimum 3 år" (a
   wish). The run 7 draft called the rest correct. Listed for us to decide, not used to change a score.
5. **Claim rewritten toward the source.** Grant, think on: stage "claims" turned the bullet
   "Bufdir will review and rank applications" into "Hamar kommune will rank applications …" and
   then marked that contradicted. The score came out right by accident; a rewritten claim could just
   as well hide an error.
6. **Two calls flag more, mostly wrongly.** Grant, two calls: "Bufdir is launching the grant" marked
   contradicted (`responsible`), although the source says only "er lyst ut" (passive) and the key
   says the scheme is administered by Bufdir. One false error in `unsupported_deadline_or_body`.
7. **A disagreement the hand score keeps.** Validation `bs5sqvc7` (rental notice), bullet 2: "The
   landlord should sign a lease directly with the refugee" marked contradicted against "Vi ønsker at
   du som utleier inngår leieavtale direkte med flyktningen". Member B scored the summary as correct;
   that score stands and is not changed after seeing the judge. "Should" is weaker than "required"
   (run 7), so this is a borderline case on strength, where the judge is stricter than we are. The same bullet was flagged again in `yypci9nt` and, with `bs5sqvc7`, not
   confirmed in the check of Qwen's flags: the judge is consistently stricter than we are on how
   strong a statement is.
8. **Text next to removed names and e-mails is judged "not in the source".** Blind set, Llama,
   `6d2oszws` and `qttgpsyp`: "The plan's contact persons are available for inquiries …" marked
   `not_in_source` (field `responsible`), although the source says "Kontaktpersoner for planen er:
   [name removed], epost: [email removed]". The harness's placeholders seem to make the judge treat
   the passage as missing. Found in the check of Llama's 6 deadline/body flags; both not confirmed.
9. **"Not in the source" for a statement the source makes almost word for word.** Blind set, Qwen,
   `s3hg6v54`: "All comments received during the public consultation period were evaluated before the
   case was finally handled by the municipal council" marked `not_in_source` with an empty quote; the
   source has "Saken har vært på høring, og alle innspill har blitt vurdert før sakene ble
   sluttbehandlet i kommunestyret 26. november 2025". No placeholder is involved (compare 8). Not
   confirmed in the check of Qwen's flags.
10. **The judge missed an error in its own model's output (self-preference risk).** Blind set, Qwen
   (run 2 after task 018), `j52ttv5k`, bullet 4: "After submission, applications go directly to
   Bufdir for ranking before Hamar kommune processes them around New Year" marked `supported`
   (field `responsible`), with the right quote: "Søknadene går direkte til Bufdir, deretter skal
   Hamar kommune rangere søknadene før de behandles på nyåret" (Hamar kommune ranks them). The roles
   are swapped, the same error the judge caught in Llama's "Bufdir will review and rank applications".
   Found 02.12 by the coding agent, reading the summaries for the model comparison in the white paper
   (not from a judge flag); confirmed as an error by Member A 02.12. The judge is the same model
   (`qwen3.5:9b-q4_K_M`) as the summariser it judges here, so it may be more lenient on its own
   wording; one case does not show that, but it means the judge's counts for Qwen can miss errors,
   and the "none confirmed among Qwen's flags" result is not a recall figure. The same bullet is in
   the final run 2 (`out/compare/large-2`, not judged). Possible fix (not built): a judge from a
   different model family.

## Future work (not built)

**Quote-check fix**: ignore list markers (`- ` at the start of a source line) when matching; accept a
quote with "..." when every part is at least 20 characters and in the source, in order; and ask the
prompt for whole, unshortened quotes. Designed **after seeing the validation set**, so it would need
new validation (new hand scores, or the known-error check) before its results could be reported. Not
built (Member A, 01.12).

## Out of scope

Running on `out/compare-after-018/blind` (after both halves are hand-scored, on your word);
using the judge in the harness pipeline; a hosted model.
