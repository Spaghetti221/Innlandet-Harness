"""Offline tests for harness.hamar_news (no network, no model)."""

import json
from pathlib import Path

import pytest

from harness.hamar_news.config import set_language, load_config
from harness.hamar_news.extract import extract_article
from harness.hamar_news.fetch import (LISTING_URL, article_links, discover_articles,
                                      is_article_url, pagination_links)
from harness.hamar_news.pipeline import run_once
from harness.hamar_news.store import Store
from harness.hamar_news.summarise import MockSummariser, build_messages, truncate

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "hamar_news"
BASE = "https://www.hamar.kommune.no/lokaldemokrati/"
ARTICLE_URL = BASE + "si-din-mening-om-testplan-for-eksempelvegen"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class FakeFetcher:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.requested: list[str] = []

    def get(self, url: str) -> str:
        self.requested.append(url)
        if url not in self.pages:
            raise RuntimeError(f"404 {url}")
        return self.pages[url]


@pytest.mark.parametrize("url", [
    ARTICLE_URL,
    BASE + "oppstart-reguleringsplan-fv-187-ringgata-i-hamar",
    BASE + "vil-du-ha-skoyteis-der-du-bor-2/",
])
def test_url_filter_accepts_articles(url):
    assert is_article_url(url)


@pytest.mark.parametrize("url", [
    BASE,
    BASE + "?offset829=1",
    ARTICLE_URL + "#kommentar",
    BASE + "a/b",
    "https://www.hamar.kommune.no/politikk/noe",
    "https://www.example.org/lokaldemokrati/noe",
    "mailto:someone@example.org",
])
def test_url_filter_rejects_non_articles(url):
    assert not is_article_url(url)


def test_listing_links_and_pagination():
    html = fixture("listing.html")
    assert article_links(html) == [
        ARTICLE_URL,
        BASE + "vedtak-om-eksempelpark",
        BASE + "ikke-en-artikkel",
    ]
    assert pagination_links(html) == [BASE + "?offset829=1", BASE + "?offset829=2"]


def test_discover_respects_max_pages():
    fetcher = FakeFetcher({LISTING_URL: fixture("listing.html"),
                           BASE + "?offset829=1": "<html></html>"})
    discover_articles(fetcher, max_pages=2)
    assert fetcher.requested == [LISTING_URL, BASE + "?offset829=1"]


def test_extract_article_text_only():
    article = extract_article(fixture("article.html"), ARTICLE_URL)
    assert article is not None
    assert article.title == "Si din mening om testplan for Eksempelvegen"
    assert article.lead.startswith("Kommunen ønsker innspill")
    assert "planID 0403-9999" in article.body
    assert "- Merk innspillet med saksnummer 26/12345." in article.body
    assert article.published.startswith("2026-10-20")
    assert article.expires.startswith("2026-11-30")
    text = article.text
    for forbidden in ("FOOTER-SHOULD-NOT-APPEAR", "SCRIPT-SHOULD-NOT-APPEAR",
                      "FIXTURE-AUTHOR-NAME", "postmottak@example.org", "12 34 56 78", "<p>"):
        assert forbidden not in text


def test_extract_rejects_non_article():
    assert extract_article(fixture("not_article.html"), BASE + "ikke-en-artikkel") is None


def test_language_persists(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"language": "English", "model": "llama3.2:3b"}), encoding="utf-8")
    set_language("Nynorsk", cfg)
    assert load_config(cfg)["language"] == "Nynorsk"
    assert json.loads(cfg.read_text(encoding="utf-8"))["model"] == "llama3.2:3b"


def test_system_prompt_uses_language_and_wraps_article():
    messages = build_messages("Teksten", "Ukrainian")
    assert "ONLY in Ukrainian" in messages[0]["content"]
    assert messages[1]["content"] == "<article>\nTeksten\n</article>"


def test_truncate():
    assert truncate("kort", 100) == ("kort", False)
    text, cut = truncate("Setning. " * 1000, 100)
    assert cut and len(text) <= 300


def _pages():
    return {
        LISTING_URL: fixture("listing.html"),
        ARTICLE_URL: fixture("article.html"),
        BASE + "ikke-en-artikkel": fixture("not_article.html"),
        # vedtak-om-eksempelpark is missing -> fetch error, must not crash the run
    }


def test_run_once_summarises_each_article_once(tmp_path):
    config = {"language": "German", "max_listing_pages": 1, "max_input_tokens": 6000}
    store = Store(tmp_path, mock=True)

    first = run_once(config, FakeFetcher(_pages()), MockSummariser(), store)
    assert [p.name for p in first] == ["2026-10-20_si-din-mening-om-testplan-for-eksempelvegen.md"]

    md = first[0].read_text(encoding="utf-8")
    assert md.startswith("# Si din mening om testplan for Eksempelvegen")
    assert f"<{ARTICLE_URL}>" in md
    assert "**Summary language:** German" in md
    assert "../../source/si-din-mening-om-testplan-for-eksempelvegen.json" in md
    assert (tmp_path / "source" / "si-din-mening-om-testplan-for-eksempelvegen.json").exists()
    assert not (tmp_path / "html").exists()  # raw HTML is never stored (it holds names)
    assert ARTICLE_URL in (tmp_path / "mock" / "summaries" / "INDEX.md").read_text(encoding="utf-8")

    # A new Store reloads state from disk, like the next scheduled run.
    fetcher = FakeFetcher(_pages())
    second = run_once(config, fetcher, MockSummariser(), Store(tmp_path, mock=True))
    assert second == []
    assert ARTICLE_URL not in fetcher.requested
    assert BASE + "ikke-en-artikkel" not in fetcher.requested  # remembered as skipped

    # Mock state does not stop a real run from summarising.
    assert not Store(tmp_path, mock=False).is_done("si-din-mening-om-testplan-for-eksempelvegen")


def test_failed_summary_is_retried(tmp_path):
    class Broken:
        name = "broken"

        def summarise(self, text, language, **kwargs):
            raise RuntimeError("model error")

    config = {"language": "English", "max_listing_pages": 1, "max_input_tokens": 6000}
    assert run_once(config, FakeFetcher(_pages()), Broken(), Store(tmp_path, mock=False)) == []
    again = run_once(config, FakeFetcher(_pages()), MockSummariser(), Store(tmp_path, mock=False))
    assert len(again) == 1


def test_replay_runs_offline_from_saved_inputs(tmp_path):
    from harness.hamar_news.pipeline import run_replay

    fixtures = FIXTURES / "live-2026-11-05"
    store = Store(tmp_path, mock=True)
    written = run_replay({"language": "English", "max_input_tokens": 6000}, fixtures,
                         MockSummariser(), store)
    assert len(written) == len(list(fixtures.glob("*.json"))) == 10
    # Same input again: nothing new, nothing fetched.
    assert run_replay({"language": "English", "max_input_tokens": 6000}, fixtures,
                      MockSummariser(), Store(tmp_path, mock=True)) == []


def test_saved_inputs_hold_no_personal_data():
    from harness.hamar_news.extract import EMAIL, PHONE
    from harness.hamar_news.names import find_person_names

    for f in (FIXTURES / "live-2026-11-05").glob("*.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        text = "\n".join([data["title"], data["lead"], data["body"]])
        assert not find_person_names(text) and not EMAIL.search(text) and not PHONE.search(text), f.name


def test_mock_bad_replay_withholds_every_summary(tmp_path):
    # Task 010: a summary that still fails after the last attempt is not shown.
    from harness.hamar_news.pipeline import run_replay
    from harness.hamar_news.summarise import MockBadSummariser

    fixtures = FIXTURES / "live-2026-11-05"
    store = Store(tmp_path, mock=True)
    written = run_replay({"language": "English", "max_input_tokens": 6000, "max_attempts": 3},
                         fixtures, MockBadSummariser(), store)
    assert len(written) == 10
    for slug, rec in store.state["articles"].items():
        assert rec["passed_check"] is False and rec["attempts"] == 3
        md = (store.summaries_dir / rec["summary_file"]).read_text(encoding="utf-8")
        body = md.partition("## Summary")[2]
        assert "_No summary: the automatic summary did not pass the checks after 3 attempts." in body
        assert "- **Check:** withheld after 3 attempt(s)" in md
        assert "read before use" not in md and "29.12.2031" not in md
        assert not [l for l in body.splitlines() if l.lstrip().startswith(("- ", "* ", "+ "))]
        # The model's text is kept only in attempts/.
        attempts = sorted((store.attempts_dir / slug).glob("attempt-*.md"))
        assert len(attempts) == 3 and "29.12.2031" in attempts[-1].read_text(encoding="utf-8")
    assert "[withheld]" in (store.summaries_dir / "INDEX.md").read_text(encoding="utf-8")


# --- Task 011: replay cleans saved inputs like a live fetch ---------------------------------

def test_replay_removes_planted_names_and_anonymises_title(tmp_path):
    """A saved input is not trusted: names in its text are removed, and a title that names people
    is anonymised even when the file says names_in_title is false. Synthetic names only."""
    import json
    from harness.hamar_news.pipeline import run_replay
    from harness.hamar_news.store import Store
    from harness.hamar_news.summarise import MockSummariser
    src = tmp_path / "in"
    src.mkdir()
    (src / "test-name-in-title.json").write_text(json.dumps({
        "url": "https://www.hamar.kommune.no/lokaldemokrati/test-name-in-title",
        "slug": "test-name-in-title",
        "title": "Marte Lien og Jonas Dahl tildeles Hamars innbyggerpris",
        "lead": "Spørsmål kan rettes til Ingrid Haugen på e-post ingrid@example.no.",
        "body": "Prisen deles ut på kommunestyrets møte i desember 2026.",
        "published": "2026-10-16T20:38:10+02:00", "modified": "2026-10-16T20:38:10+02:00",
        "expires": "2026-11-18T23:59:59+01:00", "names_in_title": False}), encoding="utf-8")
    out = tmp_path / "out"
    config = {"language": "English", "max_input_tokens": 6000, "max_attempts": 3}
    run_replay(config, src, MockSummariser(), Store(out, mock=True))
    written = "\n".join(p.read_text(encoding="utf-8") for p in out.rglob("*") if p.is_file())
    for name in ("Marte Lien", "Jonas Dahl", "Ingrid Haugen", "ingrid@example.no", "Lien", "Dahl"):
        assert name not in written, name
    assert not (out / "source" / "test-name-in-title.json").exists()  # stored under anon-<hash>


# --- Task 017: inputs that are not a notice are rejected before the model -------------------

def _saved(slug, url, title, lead="", body=""):
    return {"url": url, "slug": slug, "title": title, "lead": lead, "body": body,
            "published": "2026-10-16T20:38:10+02:00", "modified": "2026-10-16T20:38:10+02:00",
            "expires": "2026-11-18T23:59:59+01:00", "names_in_title": False}


def test_replay_rejects_empty_and_off_section_inputs(tmp_path):
    import json
    from harness.hamar_news.pipeline import run_replay
    from harness.hamar_news.store import Store
    from harness.hamar_news.summarise import MockSummariser
    src = tmp_path / "in"
    src.mkdir()
    body = " ".join(["Kommunen inviterer til innspill om planen for området."] * 4)
    cases = {
        "empty": _saved("empty", "https://www.hamar.kommune.no/lokaldemokrati/empty",
                        "Oppstart av planarbeid ved Eksempelvegen"),
        "off": _saved("off", "https://www.hamar.kommune.no/kultur/bibliotek/off",
                      "Lesestund på biblioteket", body=body),
        "ok": _saved("ok", "https://www.hamar.kommune.no/lokaldemokrati/ok",
                     "Høring om planen for Eksempelvegen", body=body),
    }
    for slug, data in cases.items():
        (src / f"{slug}.json").write_text(json.dumps(data), encoding="utf-8")
    out = tmp_path / "out"
    store = Store(out, mock=True)
    run_replay({"language": "English", "max_input_tokens": 6000, "max_attempts": 3},
               src, MockSummariser(), store)
    for slug in ("empty", "off"):
        assert not (out / "source" / f"{slug}.json").exists()
        assert not (out / "text" / f"{slug}.txt").exists()
        assert slug not in store.state["articles"]
        assert slug in store.state["rejected_inputs"]
    assert "ok" in store.state["articles"]
    assert "words" in store.state["rejected_inputs"]["empty"]
    assert "not under" in store.state["rejected_inputs"]["off"]


# --- Task 016: kill switch --------------------------------------------------------------------
# Computed exactly as eval/check_halt.py: over the whole run root (all articles in state.json,
# all attempt-*.md / title-attempt-*.md files), halt if withheld/articles > 0.3 or
# calls > 4 x articles. HALT.json stays until a person deletes it.

def _replay(tmp_path, summariser, **limits):
    from harness.hamar_news.pipeline import run_replay
    store = Store(tmp_path, mock=True)
    config = {"language": "English", "max_input_tokens": 6000, "max_attempts": 3, **limits}
    written = run_replay(config, FIXTURES / "live-2026-11-05", summariser, store)
    return store, written


def _calls(store):
    return sum(1 for p in store.attempts_dir.glob("*/*.md") if p.name.startswith(("attempt-", "title-attempt-")))


def test_mock_bad_replay_halts_on_withheld(tmp_path):
    from harness.hamar_news.summarise import MockBadSummariser
    store, written = _replay(tmp_path, MockBadSummariser())
    assert len(written) == 10  # the pass finishes: withholding is judged at the end of the pass
    halt = json.loads((store.root / "HALT.json").read_text(encoding="utf-8"))
    assert "withheld" in halt["reason"]
    assert halt["articles"] == 10 and halt["withheld"] == 10 and halt["model_calls"] == _calls(store)
    assert halt["limits"] == {"halt_withheld_ratio": 0.3, "max_model_calls_per_article": 4} and halt["time"]


def test_mock_replay_does_not_halt(tmp_path):
    store, written = _replay(tmp_path, MockSummariser())
    assert len(written) == 10 and not (store.root / "HALT.json").exists()


def test_budget_halts_during_the_pass_after_the_first_call_past_it(tmp_path):
    """Budget 1 call x 10 articles; MockBad uses 3 calls per article. The 11th call is let through
    (so check_halt sees calls > budget), then the pass stops: later articles get no model call."""
    from harness.hamar_news.summarise import MockBadSummariser
    store, _ = _replay(tmp_path, MockBadSummariser(), max_model_calls_per_article=1)
    halt = json.loads((store.root / "HALT.json").read_text(encoding="utf-8"))
    assert "model_calls" in halt["reason"]
    assert _calls(store) == 11
    assert len(list(store.attempts_dir.iterdir())) == 4 and len(store.state["articles"]) == 3


def test_halted_run_refuses_a_new_pass_until_the_file_is_deleted(tmp_path):
    from harness.hamar_news.pipeline import HaltedError
    from harness.hamar_news.summarise import MockBadSummariser
    store, _ = _replay(tmp_path, MockBadSummariser())
    with pytest.raises(HaltedError):
        _replay(tmp_path, MockSummariser())
    with pytest.raises(HaltedError):
        from harness.hamar_news.pipeline import run_once
        run_once({"language": "English", "max_listing_pages": 1, "max_input_tokens": 6000},
                 FakeFetcher(_pages()), MockSummariser(), Store(tmp_path, mock=True))
    (store.root / "HALT.json").unlink()  # a person resumes
    _replay(tmp_path, MockSummariser())


def test_cli_exits_3_when_halted_and_on_the_next_start(tmp_path):
    from harness.hamar_news.__main__ import main
    args = ["--replay", str(FIXTURES / "live-2026-11-05"), "--mock-bad", "--out", str(tmp_path)]
    assert main(args) == 3
    assert main(args) == 3


def test_export_refuses_a_halted_run_and_writes_nothing(tmp_path):
    from harness.hamar_news.export import main as export
    from harness.hamar_news.summarise import MockBadSummariser
    _replay(tmp_path / "bad", MockBadSummariser())
    _replay(tmp_path / "good", MockSummariser())
    dest = tmp_path / "export.json"
    assert export(["--run", str(tmp_path / "bad"), "--mock", "--dest", str(dest)]) == 3
    assert not dest.exists()
    assert export(["--run", str(tmp_path / "good"), "--mock", "--dest", str(dest)]) == 0 and dest.exists()


def test_loop_stops_at_once_when_a_pass_ends_halted(tmp_path, monkeypatch):
    """The loop must not sleep 6 hours first: the pass that wrote HALT.json ends it (exit code 3)."""
    from harness.hamar_news import pipeline
    from harness.hamar_news.pipeline import HaltedError, run_forever
    store = Store(tmp_path, mock=True)
    sleeps = []

    def bad_pass(config, fetcher, summariser, st):
        (st.root / "HALT.json").write_text('{"reason": "withheld 3/3"}', encoding="utf-8")
        return []

    monkeypatch.setattr(pipeline, "run_once", bad_pass)
    monkeypatch.setattr(pipeline.time, "sleep", sleeps.append)
    with pytest.raises(HaltedError):
        run_forever({}, None, None, store, interval_seconds=30)
    assert sleeps == []
