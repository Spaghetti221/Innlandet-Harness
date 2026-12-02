# LLM judge for Level 2 (task 021)

Brief 3.1 allows an LLM judge "provided the judging prompt and its known failure modes are
documented". This page is that documentation. Task file: `tasks/021-llm-judge.md` (decisions,
measurements, every prompt change and why).

## What it is for

Level 2 asks whether every statement a summary makes about the responsible body, what is happening,
where, what residents can do, the deadline and the case number is supported by the source. Code
already checks numbers (task 008), units (019), the deadline date (020), dates and names (Level 1,
NER), and that an evidence quote exists (009). None of that can see whether the English bullet
*means* what the Norwegian source says: the wrong body acting, an open office day called a
consultation, a wish turned into a requirement. The judge is for that, and only for that.

We do not trust one overall verdict from a model, so the judge is decomposed and checked by code,
like the harness.

## Design

```
summary bullets + Norwegian source (title, lead, body) + answer key (eval/keys, without known_errors)
        │
        ▼  one model call per summary, JSON schema enforced (Ollama `format`)
claims: for each bullet its separate claims, each with
        field   (responsible | what | where | residents_can | deadline | case_number | other)
        verdict (supported | contradicted | not_in_source)
        quote   (Norwegian, copied from the source)
        │
        ▼  code
1. answer check: valid JSON, every bullet has a claim, numbers in range; otherwise the problems
   are sent back (at most 2 retries), then the summary is "uncertain"
2. quote check: after quote/dash/whitespace/case normalisation, ≥ 20 characters and inside the
   title, lead or body; "supported" without a valid quote becomes "unsupported_no_quote"
3. counting: unsupported claims about responsible or deadline → unsupported_deadline_or_body,
   all others → unsupported_other; level2_pass = 1 only if both are 0 and nothing is uncertain
```

- Code: `judge/` (imports nothing from `harness/` or `eval/`). Run: `python -m judge.run`;
  compare with hand scores: `python -m judge.compare`. Tests: `tests/test_judge.py`,
  `tests/test_judge_compare.py` (mock model, offline).
- Model: `qwen3.5:9b-q4_K_M` in local Ollama, temperature 0, `num_ctx` 8192, **thinking off**,
  one sample per summary. Nothing leaves the machine.
- Why one call and thinking off: measured on three development summaries (tasks/021): one call
  with thinking off 59 s per summary (about 57 minutes for 58), thinking on 505 s, two calls 104 s.
- The key's `known_errors` (errors of earlier runs) is never shown to the model.
- Also built, not used for the blind result: `--mode two` (claims, then verdicts, in two calls) and
  `--votes 3` (verdicts three times, temperature 0, then 0.7 with seeds 1 and 2; majority, else
  "uncertain"). At temperature 0 the same call returns the same tokens, so voting needs the higher
  temperature to mean anything.

## The judging prompts

Versioned files; the blind run used v1 (sha256 in `out/judge/manifest.json`):

- [`judge/prompts/one-call-v1.txt`](../judge/prompts/one-call-v1.txt): the prompt used.
- [`judge/prompts/claims-v1.txt`](../judge/prompts/claims-v1.txt) and
  [`judge/prompts/verify-v1.txt`](../judge/prompts/verify-v1.txt): the two-call variant.

Code appends the JSON schema to the prompt (as the Ollama docs advise) and builds the user message:
`SOURCE (Norwegian)` with title, lead and body; `KEY (notes by people)`; `SUMMARY BULLETS`, numbered.

## How it is measured

`out/compare-after-018/blind`: 58 blind summaries (two models, three runs each). The judge scores all
58; we hand-score 10 (`validation-ids.txt`, drawn with seed 2026, 5 per member) without seeing the
judge's verdicts, and compare with `judge.compare`. Recall on hand-found errors is the main number:
a judge that misses errors we found is not usable as a Level 2 score. The validation set had no
hand-found error, so recall comes from the known-error check below. Errors the judge finds that we
did not are listed separately; they never change a hand score.

### Results (prompts v1)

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

**Check of the judge's flags (not blind scoring).** Llama's 6 deadline/body flags with a real verdict
were read by Member B with the model and the judge's verdict visible. Result (Member B, 01.12): **4 of 6 judge flags confirmed**: the Bufdir ranking (`5b5c0n03`,
`8e1xbv8n`: "Bufdir will review and rank applications", source "deretter skal Hamar kommune rangere
søknadene") and the Ringgata consultation start (`7bgpjlzb`, `94s2nceg`: "The public consultation
for the plan starts on November 10th", source: an open office day on 10 November). **2 not confirmed**:
the contact-person bullets (`6d2oszws`, `qttgpsyp`), where the source lists the contact persons with
names and e-mail addresses removed and the judge said `not_in_source` (failure mode 8). The judge
filed the Ringgata flags under `deadline`; the deadline in those bullets (18 November) is right, the
error is the kind of event. No score was changed. Marked list: `out/judge/check-llama-6.md`.

**The same check for Qwen** (its 3 summaries with a real-verdict flag, any field; one is a validation summary whose hand score stands). Result (Member B, 01.12): **0 of 3 Qwen judge flags confirmed.** `bs5sqvc7` and `yypci9nt` (rental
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


### Known-error check (recall)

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

## Known failure modes

1 to 6 seen on development data (run 7) before the blind run; 2 extended and 7 added from the validation set; 8 and 9 from the checks of the judge's flags; 10 from reading the summaries (02.12).

1. **Category wrong, score right.** Source "Kommunen rangerer søknadene før de sendes til Bufdir",
   claim "Bufdir ranks the applications": the judge said `not_in_source` with the right quote, where
   `contradicted` is correct. Both count as unsupported, so the score is right.
2. **A true claim fails the quote check.** The model glues two real sentences together across a
   heading, shortens a quote with "...", or changes `"` to `'`. The quote is then not in the source
   word for word, and code makes the claim `unsupported_no_quote`: a false error caused by the check
   that stops invented quotes. On the blind validation set: the model **left out the `- ` list markers** when it
   quoted a bulleted list as one passage (`km7figyj`, `vy9ox1on`), a quote of 15 characters
   ("i Hamar rådhus.", `s60mi196`), and a quote shortened with "..." whose two parts are both in the
   source (`s60mi196`). 3 of the 4 validation flags.
   Not fixed in v1 (see *Future work*).
3. **Judges units although told not to.** "4% … 5.7%" against "4 promille … 5,7 promille" marked
   contradicted with thinking off. Right in fact, and it agrees with the hand score, but it is the
   unit check's job (task 019), so errors can be counted twice in reports that add both.
4. **Thinking off is a limit.** With thinking on the judge followed the unit rule and was stricter
   on "must" vs. "would like" ("Hamar kommune ønsker at husleieavtalen inngås for minimum 3 år"),
   but it took 8 times longer and filled the context window every time.
5. **Claims rewritten toward the source.** Once, the claim step turned "Bufdir will review and rank
   applications" into "Hamar kommune will rank applications …". The score was right by accident; a
   rewritten claim can hide an error.
6. **Two calls flag more, mostly wrongly** (not used): "Bufdir is launching the grant" marked
   contradicted, although the source only says "er lyst ut".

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
