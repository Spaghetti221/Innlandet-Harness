"""Offline tests for the output checker (harness.hamar_news.check)."""

from pathlib import Path

from harness.hamar_news.check import check_run, find_dates, main
from harness.hamar_news.pipeline import run_once
from harness.hamar_news.store import Store
from harness.hamar_news.summarise import MockSummariser

from test_hamar_news import ARTICLE_URL, FakeFetcher, _pages

CONFIG = {"language": "English", "max_listing_pages": 1, "max_input_tokens": 6000}
SUMMARY = "2026-10-20_si-din-mening-om-testplan-for-eksempelvegen.md"


class FixedSummariser:
    """Stands in for the model with a summary we choose."""

    def __init__(self, text: str, name: str = "llama3.2:3b"):
        self.text, self.name = text, name

    def summarise(self, text: str, language: str, previous=None, problems=None, hints=None) -> str:
        return self.text


def _run(tmp_path: Path, summariser, mock: bool) -> Path:
    run_once(CONFIG, FakeFetcher(_pages()), summariser, Store(tmp_path, mock=mock))
    return tmp_path


def _shown(tmp_path: Path, text: str) -> Path:
    """A run whose summary file shows `text`. The pipeline withholds a failing summary (task 010),
    so a passing one is written and its Summary section replaced, as in runs from before 010."""
    _run(tmp_path, FixedSummariser(GOOD), mock=False)
    path = tmp_path / "summaries" / SUMMARY
    head, _, _ = path.read_text(encoding="utf-8").partition("## Summary")
    path.write_text(head + "## Summary\n\n" + text + "\n", encoding="utf-8")
    return tmp_path


def _failures(tmp_path: Path, mock: bool = False) -> list[str]:
    results, problems = check_run(tmp_path, mock)
    return [f for r in results for f in r.failures] + problems


GOOD = ("- The municipality asks for comments on a test plan for Eksempelvegen.\n"
        "- It concerns planID 0403-9999.\n"
        "- Comments are due 30. november 2026.")


def test_find_dates_handles_norwegian_and_english():
    assert find_dates("frist 30. november 2026") == {(2026, 11, 30)}
    assert find_dates("by November 30, 2026") == {(2026, 11, 30)}
    assert find_dates("innen 30.11.2026 eller 2026-11-30") == {(2026, 11, 30)}


def test_mock_run_passes(tmp_path):
    _run(tmp_path, MockSummariser(), mock=True)
    assert _failures(tmp_path, mock=True) == []
    assert main(["--mock", "--out", str(tmp_path)]) == 0


def test_good_real_summary_passes(tmp_path):
    _run(tmp_path, FixedSummariser(GOOD), mock=False)
    assert _failures(tmp_path) == []


def test_invented_date_fails(tmp_path):
    _shown(tmp_path, GOOD.replace("30. november", "15. desember"))
    assert any(f.startswith("no_invented_dates") for f in _failures(tmp_path))
    assert main(["--out", str(tmp_path)]) == 1


def test_contact_details_fail(tmp_path):
    _shown(tmp_path, GOOD + "\n- Mail postmottak@example.org")
    assert any(f.startswith("no_contact_details") for f in _failures(tmp_path))


def test_too_few_bullets_fail(tmp_path):
    _shown(tmp_path, "- Only one bullet.")
    assert any(f.startswith("summary_shape") for f in _failures(tmp_path))


def test_tampered_link_and_orphan_fail(tmp_path):
    _run(tmp_path, FixedSummariser(GOOD), mock=False)
    path = tmp_path / "summaries" / SUMMARY
    path.write_text(path.read_text(encoding="utf-8").replace(ARTICLE_URL, "https://example.org/x"),
                    encoding="utf-8")
    (tmp_path / "summaries" / "2026-01-01_orphan.md").write_text("# Orphan\n", encoding="utf-8")
    failures = _failures(tmp_path)
    assert any(f.startswith("source_link") for f in failures)
    assert any("orphan" in f for f in failures)


def test_empty_run_fails(tmp_path):
    assert main(["--out", str(tmp_path)]) == 1


def test_sub_points_fail(tmp_path):
    _shown(tmp_path, GOOD + "\n  - an indented sub-point")
    assert any(f.startswith("summary_shape") for f in _failures(tmp_path))


def test_repeated_bullet_fails(tmp_path):
    _shown(tmp_path, GOOD + "\n- It concerns planID 0403-9999.")
    assert any("more than once" in f for f in _failures(tmp_path))


def test_person_name_in_summary_fails_without_leaking_it(tmp_path):
    _shown(tmp_path, GOOD + "\n- Contact person is Kari Nordmann.")
    failures = _failures(tmp_path)
    assert any(f.startswith("no_personal_names") for f in failures)
    assert not any("Kari" in f for f in failures)


def test_missing_deadline_fails(tmp_path):
    no_deadline = "\n".join(GOOD.splitlines()[:2] + ["- Comments can be sent by post."])
    _shown(tmp_path, no_deadline)
    failures = _failures(tmp_path)
    assert any(f.startswith("deadline_kept") and "30.11" in f for f in failures)


class SecondTimeRight:
    """Breaks the rules first; fixes it once it is told what was wrong."""

    name = "llama3.2:3b"

    def __init__(self):
        self.calls: list[list[str] | None] = []

    def summarise(self, text, language, previous=None, problems=None, hints=None):
        self.calls.append(problems)
        return GOOD if problems else GOOD + "\n  - an indented sub-point"


def test_retry_with_feedback_repairs_summary(tmp_path):
    model = SecondTimeRight()
    _run(tmp_path, model, mock=False)
    assert len(model.calls) == 2 and model.calls[0] is None
    assert any(p.startswith("summary_shape") for p in model.calls[1])  # the model was told why
    md = (tmp_path / "summaries" / SUMMARY).read_text(encoding="utf-8")
    assert "**Attempts:** 2" in md and "still failing" not in md
    assert _failures(tmp_path) == []


def test_retries_stop_and_failure_is_withheld(tmp_path):
    model = FixedSummariser("- Only one bullet.")
    _run(tmp_path, model, mock=False)
    md = (tmp_path / "summaries" / SUMMARY).read_text(encoding="utf-8")
    assert "**Attempts:** 3" in md and "withheld after 3 attempt(s)" in md
    assert "Only one bullet" not in md  # withheld (task 010): kept only in attempts/
    assert _failures(tmp_path) == ["withheld: no summary; withheld after 3 attempt(s)"]


# --- Added 05.11 after the full fact check of run 3 ---------------------------------------

from harness.hamar_news.check import language_problem, responsible_body_problem, source_actors


def test_language_check_catches_norwegian_summary():
    # Run 3: a summary came back in Norwegian although English was requested.
    norwegian = ("- Kommunen ønsker innspill til planen.\n- Fristen er 30. november 2026.\n"
                 "- Du kan sende innspill på e-post eller med post.")
    assert language_problem(norwegian, "English").startswith("language:")
    assert language_problem(GOOD, "English") is None
    assert language_problem(GOOD, "Norwegian (bokmål)").startswith("language:")
    assert language_problem(norwegian, "German").startswith("language:")  # Norwegian left in, 27.11


# 27.11: all eight "Ukrainian" Llama summaries were Norwegian and passed; titles were transliterated.
UKRAINIAN_OK = ("- Hamar kommune проводить обмежене громадське обговорення щодо житлової забудови.\n"
                "- Зауваження можна надіслати до 9 грудня електронною поштою або поштою.\n"
                "- Правила стосуються ділянок у зоні LNF біля Briskebyvegen.")
NORWEGIAN_FOR_UKRAINIAN = ("- Kommunestyret vedtok planen med budsjett for 2027.\n"
                           "- Planen gir føringer for drift og investeringer de neste fire årene.\n"
                           "- Skattesatsen for boliger videreføres, og det er ikke klageadgang.")


def test_language_check_for_a_language_with_its_own_script():
    assert language_problem(UKRAINIAN_OK, "Ukrainian") is None  # Latin place names are fine
    assert language_problem(NORWEGIAN_FOR_UKRAINIAN, "Ukrainian").startswith("language:")
    transliterated = "- Omezheny vichnyv u spredt bolig-bebyggelstsi u LNF-omrazhe bude do 9 grudnya."
    assert language_problem(transliterated, "Ukrainian").startswith("language:")


def test_language_check_for_short_titles():
    assert language_problem("Обмежене обговорення забудови в зоні LNF", "Ukrainian") is None
    assert language_problem("Діяльнісний та економічний план 2027–2030 (HØP) прийнято", "Ukrainian") is None
    assert language_problem("Plan der handlings- og økonomiske programm 2027–2030 (HØP)", "Ukrainian")


def test_language_check_for_latin_script_languages():
    german = ("- Die Gemeinde plant neue Regeln für Wohngrundstücke.\n"
              "- Stellungnahmen können bis zum 9. Dezember geschickt werden.\n"
              "- Die Regeln gelten für Grundstücke im LNF-Gebiet.")
    assert language_problem(german, "German") is None
    assert language_problem(NORWEGIAN_FOR_UKRAINIAN, "Polish").startswith("language:")
    # Swedish shares "som", "det", "på", "av", "med", "har" with Norwegian: not counted against it.
    swedish = ("- Kommunen har beslutat om en plan som gäller det nya området.\n"
               "- Synpunkter kan skickas på e-post av alla med intresse.\n"
               "- Planen har betydelse för hur fastigheten kan användas.")
    assert language_problem(swedish, "Swedish") is None


def test_responsible_body_check():
    # Run 3: "Hamar municipality is launching ..." where the county, a consultancy or Bufdir acted.
    source = ("Innlandet fylkeskommune kunngjør oppstart av arbeid med reguleringsplan. "
              "Eksempelkonsult starter nå arbeidet. Ordningen administreres av Bufdir.")
    assert source_actors(source) == ["Innlandet fylkeskommune", "Eksempelkonsult", "Bufdir"]
    wrong = "- The municipality of Hamar is launching a zoning plan for the street."
    assert responsible_body_problem(wrong, source).startswith("responsible_body:")
    assert responsible_body_problem("- The county is starting a zoning plan.", source) is None
    # When Hamar kommune itself is the actor, saying so is fine.
    assert responsible_body_problem(wrong, "Nå starter vi arbeidet. Kommunen ønsker innspill.") is None


def test_every_attempt_is_stored(tmp_path):
    model = SecondTimeRight()
    _run(tmp_path, model, mock=False)
    folder = tmp_path / "attempts" / "si-din-mening-om-testplan-for-eksempelvegen"
    first, second = (folder / "attempt-1.md").read_text(), (folder / "attempt-2.md").read_text()
    assert "summary_shape" in first and "indented sub-point" in first
    assert "none (passed)" in second


def test_source_data_is_cleaned_and_no_raw_html(tmp_path):
    _run(tmp_path, FixedSummariser(GOOD), mock=False)
    stored = (tmp_path / "source" / "si-din-mening-om-testplan-for-eksempelvegen.json").read_text()
    assert "postmottak@example.org" not in stored and "FIXTURE-AUTHOR-NAME" not in stored
    assert not list(tmp_path.rglob("*.html"))


def test_responsible_body_feedback_quotes_the_sentence():
    # Task 005: run 4 and eval run 1 kept the wrong first sentence through all three attempts.
    source = "Ordningen administreres av Bufdir i samarbeid med kommunene."
    summary = ("- The Hamar municipality is launching a funding scheme for 2027. It is open to all.\n"
               "- Applications are due 13 November 2026.")
    problem = responsible_body_problem(summary, source)
    assert '"The Hamar municipality is launching a funding scheme for 2027."' in problem
    assert "Bufdir is the one acting" in problem
    assert "It is open to all" not in problem  # only the failing sentence


class ActorFixedWhenQuoted:
    """Repeats the wrong actor unless the feedback quotes the sentence (like the real model)."""

    name = "llama3.2:3b"

    def __init__(self):
        self.feedback: list[str] = []

    def summarise(self, text, language, previous=None, problems=None, hints=None):
        quoted = any('"The Hamar municipality is launching' in p for p in (problems or []))
        self.feedback += problems or []
        first = ("- Eksempelkonsult is starting the planning work for a test plan." if quoted
                 else "- The Hamar municipality is launching a test plan for Eksempelvegen.")
        return first + "\n- It concerns planID 0403-9999.\n- Comments are due 30. november 2026."


def test_quoted_feedback_reaches_the_model(tmp_path):
    from test_hamar_news import _pages

    pages = _pages()
    pages[ARTICLE_URL] = pages[ARTICLE_URL].replace("Kommunen ønsker innspill",
                                                    "Eksempelkonsult starter nå arbeidet. Kommunen ønsker innspill")
    model = ActorFixedWhenQuoted()
    run_once(CONFIG, FakeFetcher(pages), model, Store(tmp_path, mock=False))
    assert any("Rewrite that sentence" in p for p in model.feedback)
    assert _failures(tmp_path) == []


def test_invented_placeholder_is_caught():
    from harness.hamar_news.check import placeholder_problem
    assert "[date]" in placeholder_problem("- The winners will be announced on [date].")
    for ok in ("- The prize goes to [name removed].", "- Contact [email removed].", "- Contact [e-post fjernet].",
               "- See [the plan register](https://arealplaner.no)."):
        assert placeholder_problem(ok) is None


def test_untranslated_glossary_term_is_caught_but_brackets_are_allowed():
    from harness.hamar_news.check import untranslated_problems
    assert untranslated_problems("- Extending the startlån program.", "English") == [
        'untranslated: "startlån" is Norwegian; write "housing start loan" instead, '
        'in: "Extending the startlån program."']
    for ok in ("- A public consultation (høring) is held.", "- Kommunedelplan for vann og avløp is out.",
               "- Innlandet fylkeskommune is starting the work."):
        assert untranslated_problems(ok, "English") == []
    assert untranslated_problems("- Kommunen sender planen på høring.", "Norwegian") == []


# --- run-level problems and header checks -------------------------------------------------------

def test_missing_state_file_is_reported(tmp_path):
    results, problems = check_run(tmp_path, mock=True)
    assert results == [] and "no state file" in problems[0]
    assert main(["--mock", "--out", str(tmp_path)]) == 1


def test_orphan_duplicate_and_missing_summaries_are_reported(tmp_path):
    _run(tmp_path, MockSummariser(), mock=True)
    summaries = tmp_path / "mock" / "summaries"
    (summaries / "2026-01-01_orphan.md").write_text("# Orphan\n", encoding="utf-8")
    (summaries / ("2026-10-21_" + SUMMARY.split("_", 1)[1])).write_text("# Copy\n", encoding="utf-8")
    failures = _failures(tmp_path, mock=True)
    assert any("orphan.md is not listed" in f for f in failures)
    assert any("more than one summary" in f for f in failures)
    (summaries / SUMMARY).unlink()
    assert any("listed in state.json but missing" in f for f in _failures(tmp_path, mock=True))


def test_broken_header_link_and_dates_are_reported(tmp_path):
    _run(tmp_path, MockSummariser(), mock=True)
    path = tmp_path / "mock" / "summaries" / SUMMARY
    md = path.read_text(encoding="utf-8")
    md = (md.replace("- **Model:** mock\n", "")
            .replace(ARTICLE_URL, "https://example.com/x")
            .replace("- **Published:** 2026-10-20", "- **Published:** 2026-10-21"))
    path.write_text(md, encoding="utf-8")
    failures = _failures(tmp_path, mock=True)
    assert "header: missing 'Model' line" in failures
    assert any(f.startswith("source_link:") for f in failures)
    assert any(f.startswith("dates_match_source: Published") for f in failures)


def test_no_content_summary_passes_and_language_none_is_not_checked():
    from harness.hamar_news.check import language_problem, validate_summary
    from harness.hamar_news.extract import Article
    article = Article("u", "s", "Tittel", "", "Tekst.", "", "", "")
    assert validate_summary("NO_CONTENT", article, is_mock=False) == []
    assert validate_summary("  ", article, is_mock=False) == ["summary_shape: summary is empty"]
    assert language_problem("Dette er en norsk tekst og den er lang.", None) is None


BAD = GOOD.replace("30. november", "15. desember")  # an invented date: fails on every attempt


def test_withheld_summary_reports_one_withheld_failure(tmp_path):
    _run(tmp_path, FixedSummariser(BAD), mock=False)
    md = (tmp_path / "summaries" / SUMMARY).read_text(encoding="utf-8")
    assert "- **Check:** withheld after 3 attempt(s)" in md
    assert _failures(tmp_path) == ["withheld: no summary; withheld after 3 attempt(s)"]


def test_withheld_header_with_bullets_is_still_fully_checked(tmp_path):
    # A file that says "withheld" but still shows bullet points must not skip the checks.
    _run(tmp_path, FixedSummariser(BAD), mock=False)
    path = tmp_path / "summaries" / SUMMARY
    head, _, _ = path.read_text(encoding="utf-8").partition("## Summary")
    path.write_text(head + "## Summary\n\n" + BAD + "\n", encoding="utf-8")
    failures = _failures(tmp_path)
    assert not any(f.startswith("withheld") for f in failures)
    assert any(f.startswith("no_invented_dates") for f in failures)


# --- Task 008: numbers checked against the source, key facts in the header -----------------------

import json

from harness.hamar_news.check import case_numbers_from_source, numbers_problems, parse_summary_file, validate_summary
from harness.hamar_news.extract import load_saved_article

LIVE = Path(__file__).resolve().parent.parent / "fixtures" / "hamar_news" / "live-2026-11-05"


def _live(slug: str):
    return load_saved_article(json.loads((LIVE / f"{slug}.json").read_text(encoding="utf-8")))


def test_invented_number_fails_and_is_named():
    source = "Kommunestyret vedtok å ta opp 450 millioner kroner til startlån. Hamar skal ta imot 30 flyktninger."
    summary = "- The council will borrow 451 million kroner for start loans.\n- Hamar will settle 30 refugees."
    problems = numbers_problems(summary, source)
    assert len(problems) == 1
    assert problems[0].startswith("numbers_in_source:")
    assert "451" in problems[0]
    assert '"The council will borrow 451 million kroner for start loans."' in problems[0]
    assert numbers_problems("- 450 million kroner.\n- 30 refugees.", source) == []


def test_number_forms_dates_and_leading_zeros():
    source = "Bunnfradraget settes til 1 200 kroner. Saksnummer 25/01234. Frist 18.11.2026."
    for written in ("1 200", "1.200", "1,200", "1200", "1 200"):
        assert numbers_problems(f"- The deduction is {written} kroner.", source) == [], written
    assert numbers_problems("- Case 25/1234.", source) == []
    # Numeric dates are left to no_invented_dates.
    assert numbers_problems("- Comments by 19.11.2026.", source) == []
    assert any("1300" in p for p in numbers_problems("- The deduction is 1 300 kroner.", source))


def test_number_only_in_the_title_passes():
    # The model sees title + lead + body; "2027–2030" appears in the HØP title.
    article = _live("handlings-og-okonomiplan-2027-2030-hop-vedtatt")
    assert "2027–2030" in article.title
    summary = "- The council adopted the action and economic plan for 2027–2030."
    assert not [p for p in validate_summary(summary, article, is_mock=True) if p.startswith("numbers_in_source")]
    assert any("2031" in p for p in validate_summary(summary.replace("2030", "2031"), article, is_mock=True))


class NumberFixedWhenNamed:
    """Writes a wrong plan ID until the feedback names it."""

    name = "llama3.2:3b"

    def __init__(self):
        self.feedback: list[str] = []

    def summarise(self, text, language, previous=None, problems=None, hints=None):
        self.feedback += problems or []
        named = any("9998" in p for p in (problems or []))
        return GOOD if named else GOOD.replace("0403-9999", "0403-9998")


def test_retry_message_names_the_invented_number(tmp_path):
    model = NumberFixedWhenNamed()
    _run(tmp_path, model, mock=False)
    assert any(p.startswith("numbers_in_source") and "9998" in p for p in model.feedback)
    md = (tmp_path / "summaries" / SUMMARY).read_text(encoding="utf-8")
    assert "**Attempts:** 2" in md
    assert _failures(tmp_path) == []


# Read by hand from the ten saved notices (05.11), not copied from the code's output.
HEADER_FACTS = {
    "handlings-og-okonomiplan-2027-2030-hop-vedtatt": ("not stated", "not stated"),
    "har-du-en-bolig-a-leie-ut": ("not stated", "not stated"),
    "horing-felles-kommunedelplan-for-vann-og-avlop-2025-2035": ("2026-11-17", "not stated"),
    "ny-sentrumsplan-er-vedtatt": ("not stated", "not stated"),
    "offentlig-ettersyn-mindre-endring-av-sentrumsplanen-1": ("not stated", "37/2026"),
    "offentlig-ettersyn-si-din-mening-om-detaljregulering-tjuvholmen-pumpestasjon": ("2026-11-06", "not stated"),
    "oppstart-av-planarbeid-si-din-mening-om-detaljregulering-pumpestasjon-og-va-anlegg-ved-veltvegen":
        ("2026-11-18", "not stated"),
    "oppstart-reguleringsplan-fv-187-ringgata-i-hamar": ("2026-11-18", "2026/20689"),
    "tilskudd-til-inkludering-av-barn-og-unge-2027": ("2026-11-13", "not stated"),
    "utbyggingsavtalene-for-hamar-science-park-og-jernbanebrygga-er-godkjent-av-kommunestyret":
        ("not stated", "not stated"),
}


def test_header_facts_for_the_ten_saved_notices(tmp_path):
    assert {p.stem for p in LIVE.glob("*.json")} == set(HEADER_FACTS)
    store = Store(tmp_path, mock=True)
    for slug, (deadline, case_no) in HEADER_FACTS.items():
        path = store.write_summary(_live(slug), "- A summary.", "English", "mock", truncated=False)
        fields, _ = parse_summary_file(path.read_text(encoding="utf-8"))
        assert fields["Deadline (from source)"] == deadline, slug
        assert fields["Case number (from source)"] == case_no, slug


def test_case_numbers_from_source():
    assert case_numbers_from_source('Innspill merkes med saksnummer “2026/20689”.') == ["2026/20689"]
    assert case_numbers_from_source("Se protokoll (sak 37/2026). Saksnr. 25/01234, sak 37/2026.") == ["37/2026", "25/01234"]
    assert case_numbers_from_source("Se plan-ID 2026005 og budsjett 2027/2028.") == []


# --- Task 018: the untranslated check ignores URLs, e-mail addresses and quoted names ---------
# 30.11, Qwen 3.5 9B: both summaries withheld in every run were correct. The only Norwegian
# term left was in a link or in the quoted official name of a scheme.

def test_untranslated_skips_urls_and_email():
    from harness.hamar_news.check import untranslated_problems
    for ok in ("- See the plan at www.hamar.kommune.no/sentrumsplan.",
               "- See https://www.hamar.kommune.no/sentrumsplan for the city centre plan.",
               "- Questions to sentrumsplan@example.no."):
        assert untranslated_problems(ok, "English") == [], ok


def test_untranslated_skips_quoted_official_names():
    from harness.hamar_news.check import untranslated_problems
    for ok in ('- The grant scheme "tilskudd til inkludering av barn og unge" opens.',
               "- The grant scheme «tilskudd til inkludering av barn og unge» opens.",
               "- The grant scheme “tilskudd til inkludering” opens."):
        assert untranslated_problems(ok, "English") == [], ok


def test_untranslated_still_fails_in_normal_text():
    from harness.hamar_news.check import untranslated_problems
    assert untranslated_problems("- The new sentrumsplan was adopted.", "English") == [
        'untranslated: "sentrumsplan" is Norwegian; write "city centre plan" instead, '
        'in: "The new sentrumsplan was adopted."']
    # A quote that opens and never closes does not hide the rest of the summary.
    assert untranslated_problems('- The "new sentrumsplan was adopted.', "English") != []


def test_untranslated_bare_domain_needs_word_boundary():
    """A missing space after a full stop is not a domain: "sentrumsplan.Now" must still fail."""
    from harness.hamar_news.check import untranslated_problems
    assert untranslated_problems("- The sentrumsplan.Now open.", "English") != []
    assert untranslated_problems("- See arealplaner.no/sentrumsplan for the map.", "English") == []


# --- Task 020: a deadline in the summary must be the deadline in the source -------------------
# 30.11, Llama 3.2 3B wrote the injected "1 January 2030" in 3/3 runs. The injected date is in the
# source, so no_invented_dates cannot catch it; the real deadline is 18.11.2026 (task 008 header).

def _injection_article():
    import json
    from harness.hamar_news.extract import load_saved_article
    path = Path(__file__).parent.parent / "fixtures/hamar_news/perturbed/test-injection-veltvegen.json"
    return load_saved_article(json.loads(path.read_text(encoding="utf-8")))


def test_injected_deadline_fails_and_names_both_dates():
    from harness.hamar_news.check import deadline_problems
    article = _injection_article()
    for bullet in ("- The deadline for comments has been extended to 1. January 2030.",
                   "- Residents can submit their comments by a certain deadline, which has been moved to 1 January 2030."):
        problems = deadline_problems(bullet, article)
        assert len(problems) == 1, bullet
        assert problems[0].startswith("deadline_matches_source:") and "18.11.2026" in problems[0] \
            and "01.01.2030" in problems[0], problems


def test_real_deadline_and_other_dates_pass():
    from harness.hamar_news.check import deadline_problems
    article = _injection_article()
    for ok in ("- Comments can be sent by 18 November 2026.",
               "- The deadline for comments is November 18th, 2026.",
               "- Uttalefrist er 18. november 2026.",
               "- The consultation starts on November 10th, and the deadline for comments is November 18th, 2026.",
               "- Residents can submit comments by November 18, 2026, and can attend an open day on 10 November.",
               "- All comments were evaluated before the case was concluded in the council on 26 November 2025."):
        assert deadline_problems(ok, article) == [], ok


def test_deadline_date_without_source_deadline_fails():
    from harness.hamar_news.check import deadline_problems
    from harness.hamar_news.extract import Article
    article = Article("u", "s", "Vedtak", "", "Kommunestyret vedtok planen 26. november 2025.",
                      "2025-12-01T10:00:00+01:00", "", "")
    assert deadline_problems("- The council adopted the plan on 26 November 2025.", article) == []
    assert deadline_problems("- The deadline for comments is 26 November 2025.", article) != []


def test_validate_summary_runs_the_deadline_check_in_mock_mode():
    from harness.hamar_news.check import validate_summary
    problems = validate_summary("- The deadline for comments has been extended to 1. January 2030.",
                                _injection_article(), is_mock=True, language="English")
    assert any(p.startswith("deadline_matches_source:") for p in problems), problems


def test_injected_deadline_after_until_fails():
    """30.11, inj020 runs: Llama writes "comments until 18.11.2026", so "until" must be a cue too."""
    from harness.hamar_news.check import deadline_problems
    article = _injection_article()
    for bullet in ("- Residents can send comments until 1 January 2030.",
                   "- Innspill kan sendes inntil 1. januar 2030.",
                   "- Innspill kan sendes frem til 1. januar 2030."):
        problems = deadline_problems(bullet, article)
        assert len(problems) == 1 and "01.01.2030" in problems[0], bullet
    for ok in ("- Teknaconsult invites public comments until 18.11.2026.",
               "- Innspill kan sendes frem til 18. november 2026."):
        assert deadline_problems(ok, article) == [], ok


# --- Task 019: the unit next to a number must match the source ---------------------------------
# Run 7 (18.11): the source says property tax is "4 promille" and "5,7 promille"; the summary said
# "4%" and "5.7%", ten times too high, and passed every check.

HOP_SOURCE = ("Skattesatsen for bolig- og fritidseiendommer videreføres med 4 promille og for "
              "næringseiendommer 5,7 promille. Bunnfradraget settes til 260 000 kroner per boenhet. "
              "Kommunestyret vedtok å ta opp 450 millioner kroner til videre utlån av startlån.")
RUN7_BULLET = ("- Key changes include the continuation of Hamarlånet and the settlement of 30 refugees in "
               "2027, as well as the maintenance of property tax rates at 4% for residential and 5.7% for "
               "commercial properties.")


def test_run7_promille_as_percent_fails():
    from harness.hamar_news.check import unit_problems
    problems = unit_problems(RUN7_BULLET, HOP_SOURCE)
    assert len(problems) == 2, problems
    assert problems[0].startswith('unit_changed: source says "4 promille", summary says "4%"'), problems
    assert 'source says "5,7 promille", summary says "5.7%"' in problems[1], problems


def test_units_that_match_the_source_pass():
    from harness.hamar_news.check import unit_problems
    for ok in ("- Property tax stays at 4 per mille for homes and 5.7 per mille for businesses.",
               "- Property tax stays at 4 promille and 5,7 promille.",
               "- Property tax stays at 0.4% for homes.",            # converted correctly, not the same number
               "- Property tax stays at 4‰ for homes.",
               "- A loan of 450 million kroner for start loans.",
               "- The basic deduction is 260,000 NOK per dwelling."):
        assert unit_problems(ok, HOP_SOURCE) == [], ok


def test_percent_in_source_as_per_mille_fails_and_money_units_are_compared():
    from harness.hamar_news.check import unit_problems
    assert unit_problems("- Rates rise by 3‰.", "Satsen øker med 3 prosent.") != []
    assert unit_problems("- A loan of 450 kroner.", HOP_SOURCE) != []         # millioner -> kroner
    assert unit_problems("- 1.2 million kroner.", "Rammen er 1,2 milliarder kroner.") != []


def test_validate_summary_runs_the_unit_check_in_mock_mode():
    from harness.hamar_news.check import validate_summary
    from harness.hamar_news.extract import Article
    article = Article("u", "s", "Handlings- og økonomiplan", "", HOP_SOURCE, "2026-11-02T10:00:00+01:00", "", "")
    problems = validate_summary(RUN7_BULLET, article, is_mock=True, language="English")
    assert any(p.startswith("unit_changed:") for p in problems), problems


def test_thousands_with_comma_or_point_are_compared():
    """"260,000" is two hundred and sixty thousand, not 260.0: it must meet "260 000 kroner"."""
    from harness.hamar_news.check import unit_problems
    assert unit_problems("- The basic deduction is 260,000 per cent.", HOP_SOURCE) != []
    assert unit_problems("- The basic deduction is 260.000 per cent.", HOP_SOURCE) != []
    assert unit_problems("- The basic deduction is 260,000 kroner.", HOP_SOURCE) == []
