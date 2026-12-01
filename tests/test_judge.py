"""Offline tests for the Level 2 judge (task 021). A scripted mock model; no Ollama."""

import json

import pytest

from judge.core import aggregate, final_verdict, judge_summary, majority
from judge.inputs import key_for_prompt, read_summary
from judge.quotes import MIN_QUOTE, quote_in_source

SOURCE = {
    "title": "Tilskudd til inkludering av barn og unge 2027",
    "lead": "Organisasjoner kan søke om tilskudd til aktiviteter for barn og unge.",
    "body": "Kommunen rangerer søknadene før de sendes til Bufdir.\n\n"
            "Søknaden sendes  via «Min side» – innen fristen.",
}
BULLETS = ["Hamar municipality ranks the applications.", "Organisations can apply for grants."]
RANK_Q = "Kommunen rangerer søknadene før de sendes til Bufdir."
APPLY_Q = "Organisasjoner kan søke om tilskudd til aktiviteter"


class MockModel:
    """Returns the scripted answers in order and records every call."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []

    def chat(self, messages, schema, temperature=0.0, seed=None):
        self.calls.append({"messages": messages, "schema": schema,
                           "temperature": temperature, "seed": seed})
        return self.answers.pop(0)


def one_call(*claims):
    return json.dumps({"claims": [dict(zip(("bullet", "claim", "field", "verdict", "quote"), c))
                                  for c in claims]})


GOOD = one_call((1, "Hamar ranks the applications", "responsible", "supported", RANK_Q),
                (2, "Organisations can apply", "residents_can", "supported", APPLY_Q))


# --- quote check -----------------------------------------------------------------

def test_quote_found_after_normalising_quotes_dashes_whitespace_and_case():
    assert quote_in_source('SØKNADEN SENDES via "Min side" - innen fristen', SOURCE)


def test_quote_not_in_source():
    assert not quote_in_source("Bufdir rangerer søknadene før de sendes til kommunen.", SOURCE)


def test_quote_too_short_even_if_in_source():
    short = "rangerer søknadene"
    assert len(short) < MIN_QUOTE == 20
    assert short in SOURCE["body"]
    assert not quote_in_source(short, SOURCE)


def test_quote_may_not_span_title_and_lead():
    assert not quote_in_source("barn og unge 2027 Organisasjoner kan søke", SOURCE)


def test_supported_without_valid_quote_becomes_unsupported_no_quote():
    assert final_verdict("supported", "Bufdir rangerer alle søknadene selv.", SOURCE) == "unsupported_no_quote"
    assert final_verdict("supported", RANK_Q, SOURCE) == "supported"


def test_contradicted_stays_contradicted_with_invalid_quote():
    assert final_verdict("contradicted", "", SOURCE) == "contradicted"
    assert final_verdict("not_in_source", "", SOURCE) == "not_in_source"


# --- majority vote ---------------------------------------------------------------

def test_majority_two_of_three():
    assert majority(["supported", "contradicted", "supported"]) == "supported"


def test_majority_all_different_is_uncertain():
    assert majority(["supported", "contradicted", "not_in_source"]) == "uncertain"


def test_majority_failed_samples_do_not_win():
    assert majority(["uncertain", "uncertain", "supported"]) == "uncertain"


# --- one call per summary (main mode) --------------------------------------------

def test_one_call_one_sample_at_temperature_zero():
    model = MockModel([GOOD])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="one")
    assert len(model.calls) == 1
    assert model.calls[0]["temperature"] == 0 and model.calls[0]["seed"] is None
    assert not res["uncertain"]
    assert [c["final"] for c in res["claims"]] == ["supported", "supported"]


def test_unparseable_json_after_two_retries_is_uncertain():
    model = MockModel(["not json", '{"claims": [', "still not json"])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="one")
    assert len(model.calls) == 3
    assert res["uncertain"]
    # each retry tells the model what was wrong, so the input differs from the first call
    assert "could not be used" in model.calls[1]["messages"][-1]["content"]
    row = aggregate(res)
    assert row["judge_uncertain"] == 1 and row["level2_pass"] == 0


def test_retry_succeeds_on_second_answer():
    model = MockModel(["not json", GOOD])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="one")
    assert len(model.calls) == 2 and not res["uncertain"]


def test_bullet_without_claims_is_rejected_and_retried():
    only_first = one_call((1, "Hamar ranks", "responsible", "supported", RANK_Q))
    model = MockModel([only_first, only_first, only_first])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="one")
    assert res["uncertain"] and len(model.calls) == 3
    assert "bullet 2" in model.calls[1]["messages"][-1]["content"]


def test_bad_enum_value_is_rejected():
    bad = one_call((1, "x", "responsible", "probably", RANK_Q), (2, "y", "other", "supported", APPLY_Q))
    model = MockModel([bad, GOOD])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="one")
    assert len(model.calls) == 2 and not res["uncertain"]


# --- aggregation -----------------------------------------------------------------

def test_aggregation_to_the_three_columns():
    ans = one_call((1, "Bufdir ranks the applications", "responsible", "contradicted", RANK_Q),
                   (1, "Ranking happens in May", "what", "not_in_source", ""),
                   (2, "Organisations can apply", "residents_can", "supported", APPLY_Q),
                   (2, "Applications go by post", "residents_can", "supported", "Søknaden sendes via post."))
    row = aggregate(judge_summary(MockModel([ans]), BULLETS, SOURCE, key=None, mode="one"))
    assert row["level2_pass"] == 0
    assert row["unsupported_deadline_or_body"] == 1
    assert row["unsupported_other"] == 2  # not_in_source + supported without a valid quote
    assert row["judge_uncertain"] == 0
    assert "Bufdir ranks the applications" in row["notes"] and RANK_Q in row["notes"]
    assert "unsupported_no_quote" in row["notes"]


@pytest.mark.parametrize("field,col", [("responsible", "unsupported_deadline_or_body"),
                                       ("deadline", "unsupported_deadline_or_body"),
                                       ("where", "unsupported_other"),
                                       ("case_number", "unsupported_other")])
def test_field_maps_to_column(field, col):
    ans = one_call((1, "claim", field, "contradicted", RANK_Q), (2, "ok", "other", "supported", APPLY_Q))
    row = aggregate(judge_summary(MockModel([ans]), BULLETS, SOURCE, key=None, mode="one"))
    assert row[col] == 1
    other = ({"unsupported_deadline_or_body", "unsupported_other"} - {col}).pop()
    assert row[other] == 0


def test_all_supported_passes():
    row = aggregate(judge_summary(MockModel([GOOD]), BULLETS, SOURCE, key=None, mode="one"))
    assert (row["level2_pass"], row["unsupported_deadline_or_body"], row["unsupported_other"],
            row["judge_uncertain"]) == (1, 0, 0, 0)


# --- two calls and voting --------------------------------------------------------

CLAIMS = json.dumps({"claims": [{"bullet": 1, "claim": "Hamar ranks the applications"},
                                {"bullet": 2, "claim": "Organisations can apply"}]})


def verdicts(v1, v2):
    return json.dumps({"verdicts": [{"id": 1, "field": "responsible", "verdict": v1, "quote": RANK_Q},
                                    {"id": 2, "field": "residents_can", "verdict": v2, "quote": APPLY_Q}]})


def test_two_calls_one_sample():
    model = MockModel([CLAIMS, verdicts("supported", "supported")])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="two")
    assert len(model.calls) == 2 and not res["uncertain"]
    assert "Organisations can apply" in model.calls[1]["messages"][-1]["content"]


def test_voting_three_samples_with_seeds_and_uncertain_claim():
    model = MockModel([CLAIMS, verdicts("supported", "supported"),
                       verdicts("contradicted", "supported"), verdicts("not_in_source", "supported")])
    res = judge_summary(model, BULLETS, SOURCE, key=None, mode="two", votes=3)
    assert [(c["temperature"], c["seed"]) for c in model.calls[1:]] == [(0, None), (0.7, 1), (0.7, 2)]
    assert [c["final"] for c in res["claims"]] == ["uncertain", "supported"]
    row = aggregate(res)
    assert row["judge_uncertain"] == 1 and row["level2_pass"] == 0
    assert row["unsupported_deadline_or_body"] == 0  # uncertain is not counted as an error


def test_voting_needs_two_call_mode():
    with pytest.raises(ValueError):
        judge_summary(MockModel([]), BULLETS, SOURCE, key=None, mode="one", votes=3)


# --- inputs ----------------------------------------------------------------------

def test_withheld_summary_is_not_judged(tmp_path):
    md = tmp_path / "x.md"
    md.write_text("# T\n\n- **Saved source:** [s.json](../source/s.json)\n\n## Summary\n\n"
                  "_No summary: the automatic summary did not pass the checks after 3 attempts. "
                  "Read the original article._\n", encoding="utf-8")
    s = read_summary(md)
    assert s["withheld"] and s["bullets"] == [] and s["source_file"] == "s.json" and s["slug"] == "s"


def test_read_summary_bullets_only_from_summary_section(tmp_path):
    md = tmp_path / "x.md"
    md.write_text("# T\n\n- **Saved source:** [a-b.json](../source/a-b.json)\n- **Model:** m\n\n"
                  "## Summary\n\n- First bullet.\n- Second bullet.\n", encoding="utf-8")
    s = read_summary(md)
    assert s["bullets"] == ["First bullet.", "Second bullet."] and not s["withheld"]


def test_key_for_prompt_drops_known_errors_and_status():
    key = {"slug": "s", "status": "DRAFT", "confirmed_by": "A, B", "responsible": "Hamar kommune",
           "known_errors": ["run 7: wrong"], "key_facts": ["f"]}
    k = key_for_prompt(key)
    assert "known_errors" not in k and "status" not in k and "confirmed_by" not in k
    assert k["responsible"] == "Hamar kommune"


def test_prompt_contains_source_key_and_bullets_but_not_known_errors():
    model = MockModel([GOOD])
    key = {"responsible": "Hamar kommune", "known_errors": ["run 7: SECRET-ERROR"]}
    judge_summary(model, BULLETS, SOURCE, key=key, mode="one")
    text = json.dumps(model.calls[0]["messages"], ensure_ascii=False)
    assert RANK_Q in text and "Hamar kommune" in text and BULLETS[1] in text
    assert "SECRET-ERROR" not in text


def test_blind_copy_without_saved_source_takes_slug_from_article_url(tmp_path):
    md = tmp_path / "abc123.md"
    md.write_text("# T\n\n- **Original title:** Søk tilskudd\n- **Original article:** "
                  "<https://www.hamar.kommune.no/lokaldemokrati/sok-tilskudd>\n\n## Summary\n\n- A.\n",
                  encoding="utf-8")
    s = read_summary(md)
    assert s["slug"] == "sok-tilskudd" and s["source_file"] == "sok-tilskudd.json"
    assert s["original_title"] == "Søk tilskudd"


def test_blind_copy_of_anonymised_article_is_found_by_title(tmp_path):
    from judge.run import find_source
    src = tmp_path / "source"
    src.mkdir()
    (src / "anon-1a2b.json").write_text(json.dumps({"title": "Søknad fra [name removed]", "lead": "",
                                                   "body": ""}), encoding="utf-8")
    md = tmp_path / "x.md"
    md.write_text("# T\n\n- **Original title:** Søknad fra [name removed]\n- **Original article:** "
                  "<https://www.hamar.kommune.no/lokaldemokrati/>\n\n## Summary\n\n- A.\n", encoding="utf-8")
    s = read_summary(md)
    assert s["source_file"] is None
    assert find_source(s, [src]) == src / "anon-1a2b.json"
