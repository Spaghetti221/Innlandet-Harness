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
a judge that misses errors we found is not usable as a Level 2 score. Errors the judge finds that we
did not are listed separately; they never change a hand score.

Results: _to fill in after the comparison._

## Known failure modes

Seen on development data (run 7) before the blind run; to be extended from the real run.

1. **Category wrong, score right.** Source "Kommunen rangerer søknadene før de sendes til Bufdir",
   claim "Bufdir ranks the applications": the judge said `not_in_source` with the right quote, where
   `contradicted` is correct. Both count as unsupported, so the score is right.
2. **A true claim fails the quote check.** The model glues two real sentences together across a
   heading, shortens a quote with "...", or changes `"` to `'`. The quote is then not in the source
   word for word, and code makes the claim `unsupported_no_quote`: a false error caused by the check
   that stops invented quotes. Not fixed in v1.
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

From the blind run: _to fill in._
