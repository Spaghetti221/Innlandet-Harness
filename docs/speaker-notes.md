# Speaker notes, week 47 demo (Group 13)

English, 20 minutes in total. A = Member A, B = Member B. Numbers are from run 7 (18.11).

## 1. Hamar Local Democracy

**0:00–0:30 · A**

Open with the one-line story: Hamar publishes notices with deadlines, in Norwegian, with no alerts. Our harness summarises them with a local model and refuses to show a summary it cannot check. Today: what it does, a live run, and what broke and how we repaired it.

## 2. You can only have your say if you know in time.

**0:30–2:00 · B**

Hamar kommune asks residents what they think about zoning plans, roads and public notices. But the notices are on one page with no alerts, they are in formal Norwegian, and each has a deadline for comments. If you don’t read Norwegian, or don’t check the page every week, you miss your chance. Our users: residents of Hamar, especially international residents.

## 3. From a Norwegian notice to a summary you can act on

**2:00–3:30 · A**

HØP is the council’s budget plan for the next four years, and it affects everyone in Hamar: housing loans, refugees, property tax. On the left is what the kommune publishes, in formal Norwegian. On the right is what our local model wrote in run 7 last night, shortened for the slide: the title is translated in its own step, and the bullets are in plain English. The first attempt still had the Norwegian word “startlån”; the check caught it and the second attempt passed. HØP is a decision, so there is no comment deadline; for hearings the app shows the deadline and case number copied from the source, with a reminder on the phone. Later we will show that this same summary also got one fact wrong.

## 4. A small local AI, checked by code

**3:30–5:00 · B**

Walk left to right. Before the AI sees a notice, names and contact details are removed. The AI is one box of four; the work is around it. The 13 checks cover language, length, every number being in the source, the case number, and no personal data. If a check fails, the failure goes back to the model as a hint and it tries again, up to three times. Still failing: withheld. Nothing reaches the app until a person runs the export command (python -m harness.hamar_news.export). That person does not read every summary: the checks decide what is withheld, and the export also leaves out any summary in which a name is found. Everything runs locally, so no notice text leaves the machine. The coding agent that helped build this is not allowed to edit the checks.

## 5. Let’s run it

**5:00–13:00 · A types, B explains**

Eight minutes. Switch to the terminal. Start the run (about 2.5 min); while it runs, point at the retry lines in the log. Then: check_summaries, check_numbers, check_withheld (1.5 min). Open one summary and show the deadline and case number from the source (1 min). Run --mock-bad and check_withheld --mock --mock-bad-run: 10 of 10 withheld (1.5 min). Show the app in the browser with npm run web (1 min). Hard stops: if the run is not done by 8:30, Ctrl+C and use out/run7. Leave the terminal by 13:00. If Ollama fails: use --mock and last night’s run7. Say out loud if something fails — the brief asks us to report it in the white paper.

## 6. Three failures we found, and what we did

**13:00–15:00 · B**

Three stories. One: in an early run the model wrote “500 million NOK” although the notice had no sum; our checks only looked at language, so it passed. Now every number of two or more digits must appear in the source, and in run 6 the retry removed it. Two: after three failed tries we used to show the last summary with “read before use”. Now it is withheld; a fake model that is always wrong proves it, 10 of 10. Three: we plant fake names in test notices. A name list caught 2 of 4, language-model name detection 3 of 4; lower-case names still leak, so that is next. Honest extra: our first name test said 0 of 3, but the fake names we invented were tagged as organisations — the test measured our names, not the scrubber. We remeasured and corrected the report.

## 7. Passing the checks is not the same as being right

**15:00–16:30 · A**

All numbers are from run 7, last night, real model. Level 1: 8 of 10 passed all 13 code checks, and the 2 that failed three times were withheld — the app shows no summary for them. The retries also fixed four summaries: an untranslated word in three, and a missing deadline for Ringgata. Level 2: we compared the 8 shown summaries with the Norwegian notices by hand. Only 3 were fully correct. The others had a wrong fact: property tax 4% instead of 4 per mille in the budget plan, Bufdir instead of Hamar kommune ranking grant applications, an open office day described as the start of a consultation, and an old pumping station that is removed, not repaired. Deadlines and case numbers were right in all of them, because code copies them. So: the code checks stop invented numbers and missing deadlines, not wrong meaning. That is what the answer keys and the stress test are for, and why we withhold rather than show something we can’t check.

## 8. Stress test it, then write it up

**16:30–20:00 · A, both answer**

30 seconds on the slide, then questions. Kill switch: the run stops if more than 30% are withheld, with at most 4 model calls per notice, and the export refuses while halted (task 016, planned, not done). We will also compare Llama 3.2 3B with a larger local model. Ask the room the three questions: is withholding right, which failure should we test hardest, is checking by hand convincing. The other member writes every answer in docs/meetings/demo-feedback-week47.md — it goes in the white paper.
