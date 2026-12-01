"""No personal names in run.log: article URLs hold the title, and check messages quote the summary."""

import logging

import requests

from harness.hamar_news import fetch
from harness.hamar_news.check import validate_summary
from harness.hamar_news.extract import clean_article
from harness.hamar_news.fetch import Fetcher, anonymous_slug, slug_of
from harness.hamar_news.names import find_person_names
from harness.hamar_news.pipeline import run_once, summarise_checked
from harness.hamar_news.store import Store

URL = "https://www.hamar.kommune.no/lokaldemokrati/pris-tildeles-kari-nordmann"
CONFIG = {"language": "English", "max_listing_pages": 1, "max_input_tokens": 6000, "max_attempts": 3}
LISTING = f'<a href="{URL}">x</a>'


def assert_clean(text: str) -> None:
    assert "kari" not in text.lower() and "nordmann" not in text.lower()


def test_retry_after_a_reset_connection_logs_no_url(monkeypatch, caplog):
    fetcher = Fetcher(delay_seconds=0)
    monkeypatch.setattr(fetcher, "_allowed", lambda url: True)
    fetcher._robots = type("R", (), {"crawl_delay": lambda self, agent: 0})()
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)

    def get(url, timeout):
        raise requests.ConnectionError(f"Max retries exceeded with url: {url}")

    monkeypatch.setattr(fetcher.session, "get", get)
    caplog.set_level(logging.INFO)
    try:
        fetcher.get(URL)
    except requests.ConnectionError:
        pass
    assert "retrying" in caplog.text and anonymous_slug(slug_of(URL)) in caplog.text
    assert_clean(caplog.text)


def test_failed_and_skipped_pages_log_no_url(tmp_path, caplog):
    class Failing:
        def get(self, url):
            if url.endswith("/lokaldemokrati/"):
                return LISTING
            response = requests.Response()
            response.status_code = 404
            raise requests.HTTPError(f"404 Not Found for url: {url}", response=response)

    class NotAnArticle(Failing):
        def get(self, url):
            return LISTING if url.endswith("/lokaldemokrati/") else "<html></html>"

    caplog.set_level(logging.INFO)
    for i, fetcher in enumerate((Failing(), NotAnArticle())):
        run_once(CONFIG, fetcher, None, Store(tmp_path / str(i), mock=True))
    assert "Could not fetch" in caplog.text and "404" in caplog.text and "Skipping" in caplog.text
    assert_clean(caplog.text)


def test_failed_check_is_logged_without_the_name_but_the_model_still_gets_the_same_feedback(caplog):
    article = clean_article("https://www.hamar.kommune.no/lokaldemokrati/x", "x", "Høring", "",
                            "Frist for merknader er 18. november 2026. " + "ord " * 30)
    bad = "- Kari Nordmann says the deadline is 1 January 2030 and høring applies.\n- b\n- c"
    given = []

    class Model:
        name = "real"

        def summarise(self, text, language, previous=None, problems=None, hints=None):
            given.append(problems)
            return bad

    caplog.set_level(logging.INFO)
    summarise_checked(Model(), article, article.text, "English", 2)
    assert "deadline_matches_source" in caplog.text and "untranslated" in caplog.text
    assert not find_person_names(caplog.text, "en")
    assert_clean(caplog.text)
    assert given[1] == validate_summary(bad, article, False, "English")  # feedback unchanged
