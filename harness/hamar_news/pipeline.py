"""One polling pass (run_once), an offline pass over saved inputs (run_replay), and the polling
loop (run_forever)."""

import json
import logging
import time
from pathlib import Path

import requests

from .check import clean_title, source_actors, title_problems, validate_summary
from .extract import Article, clean_saved_article, extract_article, reject_reason
from .fetch import discover_articles, log_error, log_name, slug_of
from .killswitch import HaltedError, crossed, limits, measure, refuse_if_halted, write_halt
from .names import PLACEHOLDER, find_person_names, ner_lang, scrub_person_names
from .store import Store
from .summarise import build_hints, needs_title_translation, truncate

log = logging.getLogger(__name__)


class BudgetExceeded(Exception):
    """The pass used more model calls than its budget (task 016); raised after the call that crossed it."""


class Budget:
    """Checks the model-call limit after every saved attempt, during the pass (task 016).
    pending() is the most articles the run can have when this pass ends (articles already in
    state.json + inputs not yet handled in this pass), so a halt here is also a halt by the
    end-of-run rule that eval/check_halt.py applies. The call that crosses the budget is let
    through on purpose: on disk the calls are then > budget, so check_halt sees the limit crossed."""

    def __init__(self, config: dict, store: Store, pending):
        self.limits, self.store, self.pending = limits(config), store, pending

    def after_call(self) -> None:
        n, withheld, calls = measure(self.store.root, self.store.state["articles"])
        if "model_calls" in crossed(n, withheld, calls, self.limits, budget_articles=self.pending()):
            raise BudgetExceeded(f"{calls} model calls")


def _end_pass(config: dict, store: Store, budget_spent: bool) -> None:
    """After every pass: halt if the run crosses a limit, computed as eval/check_halt.py does."""
    lim = limits(config)
    n, withheld, calls = measure(store.root, store.state["articles"])
    reasons = crossed(n, withheld, calls, lim)
    if budget_spent and "model_calls" not in reasons:
        # Stopped during the pass with fewer articles than budgeted: still a budget halt.
        reasons.append("model_calls")
    if reasons:
        write_halt(store.root, reasons, n, withheld, calls, lim)


def run_once(config: dict, fetcher, summariser, store: Store) -> list[Path]:
    """Fetch the listing, summarise every article not summarised before. Returns new summary paths."""
    refuse_if_halted(store.root)
    urls = discover_articles(fetcher, config["max_listing_pages"])
    new = [u for u in urls if not store.is_done(slug_of(u))]
    log.info("Found %d article links, %d new", len(urls), len(new))

    written: list[Path] = []
    left = [len(new)]
    budget = Budget(config, store, lambda: len(store.state["articles"]) + left[0] + 1)  # + the current one
    spent = False
    for url in new:
        left[0] -= 1
        try:
            html = fetcher.get(url)
        except Exception as exc:
            log.warning("Could not fetch %s: %s", log_name(url), log_error(exc))
            continue
        article = extract_article(html, url)
        if article is None:
            log.info("Skipping %s: not a single-article page", log_name(url))
            store.mark_skipped(slug_of(url))
            continue
        if article.names_in_title:
            # Names are replaced in title and text, and the slug is hashed (see extract_article).
            log.info("Anonymised article %s: its title named people", article.slug)
        if _rejected(article, store):
            continue
        try:
            path = process_article(article, config, summariser, store, budget)
        except BudgetExceeded as exc:
            log.error("Model-call budget used (%s); stopping this pass", exc)
            spent = True
            break
        except requests.ConnectionError as exc:
            log.error("Model server unreachable (%s); stopping this run, will retry next time", exc)
            break
        if path is not None:
            written.append(path)

    store.write_index()
    _end_pass(config, store, spent)
    return written


def _rejected(article: Article, store: Store) -> bool:
    """Reject an input that is not a notice before anything is stored or sent to the model."""
    reason = reject_reason(article)
    if reason is None:
        return False
    log.info("Rejected %s: %s", article.slug, reason)
    store.mark_rejected(article.slug, reason)
    return True


def process_article(article: Article, config: dict, summariser, store: Store,
                    budget: "Budget | None" = None) -> Path | None:
    """Store the cleaned article, summarise it with checks and retries, and write the summary.
    Returns the summary path, or None if summarising failed (it is retried on the next run).
    A ConnectionError from the model server is passed on so the caller can stop the run."""
    language = config["language"]
    store.save_source(article)
    store.save_text(article)
    text, truncated = truncate(article.text, config["max_input_tokens"])
    try:
        summary, attempts, problems = summarise_checked(summariser, article, text, language,
                                                        config.get("max_attempts", 3), store, budget)
    except (requests.ConnectionError, BudgetExceeded):
        raise
    except Exception as exc:
        log.error("Summarising %s failed: %s; will retry next run", article.url, exc)
        return None
    title = translate_title_checked(summariser, article, language, config.get("max_attempts", 3), store,
                                    budget)
    path = store.write_summary(article, summary, language, summariser.name, truncated,
                               attempts=attempts, problems=problems, title_translated=title)
    store.mark_done(article, path, language, summariser.name, attempts, problems, title_translated=title)
    log.info("Wrote %s", path)
    return path


def run_replay(config: dict, source_dir: Path, summariser, store: Store) -> list[Path]:
    """Summarise saved, cleaned inputs (fixtures) instead of fetching the site: no network, and
    the same input every time, so runs and evaluations can be repeated after articles expire."""
    refuse_if_halted(store.root)
    files = sorted(Path(source_dir).glob("*.json"))
    if not files:
        raise FileNotFoundError(f"no saved inputs (*.json) in {source_dir}")
    written: list[Path] = []
    left = [len(files)]
    budget = Budget(config, store, lambda: len(store.state["articles"]) + left[0] + 1)  # + the current one
    spent = False
    for f in files:
        left[0] -= 1
        # Cleaned again like a live fetch: a saved file is not trusted to be clean (task 011).
        article = clean_saved_article(json.loads(f.read_text(encoding="utf-8")))
        if article.names_in_title:
            log.info("Anonymised article %s: its title named people", article.slug)
        if store.is_done(article.slug) or _rejected(article, store):
            continue
        try:
            path = process_article(article, config, summariser, store, budget)
        except BudgetExceeded as exc:
            log.error("Model-call budget used (%s); stopping the replay", exc)
            spent = True
            break
        except requests.ConnectionError as exc:
            log.error("Model server unreachable (%s); stopping the replay", exc)
            break
        if path is not None:
            written.append(path)
    store.write_index()
    log.info("Replayed %d saved inputs from %s", len(files), source_dir)
    _end_pass(config, store, spent)
    return written


def _for_log(problems: list[str], answer: str, language: str) -> str:
    """The problems without names, for run.log: some messages quote the model's sentence (tasks 018,
    020). Only the log line changes; the feedback to the model and attempts/ keep the messages."""
    lang = ner_lang(language)
    text = "; ".join(problems)
    for name in find_person_names(answer, lang):
        text = text.replace(name, PLACEHOLDER)
    return scrub_person_names(text, lang)


def summarise_checked(summariser, article, text: str, language: str, max_attempts: int,
                      store: Store | None = None, budget: Budget | None = None) -> tuple[str, int, list[str]]:
    """Summarise, check the result with code, and if it breaks a rule, give the problems back
    to the model and let it try again. Returns the last summary, the number of attempts and
    the problems that remain (empty if the summary passed)."""
    is_mock = summariser.name == "mock"
    # Same rule as the responsible_body check, so the hint and the check never disagree.
    hints = build_hints(language, source_actors(article.text))
    previous: str | None = None
    problems: list[str] = []
    for attempt in range(1, max(1, max_attempts) + 1):
        if previous is None:
            summary = summariser.summarise(text, language, hints=hints)
        else:
            summary = summariser.summarise(text, language, previous=previous, problems=problems,
                                           hints=hints)
        problems = validate_summary(summary, article, is_mock, language)
        if store is not None:
            store.save_attempt(article.slug, attempt, summary, problems)
        if budget is not None:
            budget.after_call()
        if not problems:
            return summary, attempt, []
        log.info("Attempt %d for %s failed the check: %s", attempt, article.slug,
                 _for_log(problems, summary, language))
        previous = summary
    return summary, attempt, problems


def translate_title_checked(summariser, article, language: str, max_attempts: int,
                            store: Store | None = None, budget: Budget | None = None) -> str | None:
    """Translate the title in its own call, check it, and retry with the problems (task 014).
    Returns None when no translation is needed or none passed: the Norwegian title is then
    used, which is always correct, rather than a title that failed the check.
    A ConnectionError is passed on, like for the summary."""
    translate = getattr(summariser, "translate_title", None)
    if translate is None or not needs_title_translation(language) or not article.title.strip():
        return None
    is_mock = summariser.name == "mock"
    previous: str | None = None
    problems: list[str] = []
    try:
        for attempt in range(1, max(1, max_attempts) + 1):
            raw = translate(article.title, language, previous=previous, problems=problems or None)
            title = clean_title(raw)
            problems = title_problems(title, article, language, is_mock)
            if store is not None:
                store.save_attempt(article.slug, attempt, title, problems, kind="title")
            if budget is not None:
                budget.after_call()
            if not problems:
                return title
            log.info("Title attempt %d for %s failed the check: %s", attempt, article.slug,
                     _for_log(problems, title, language))
            previous = raw
    except (requests.ConnectionError, BudgetExceeded):
        raise
    except Exception as exc:
        log.warning("Translating the title of %s failed (%s); keeping the Norwegian title", article.slug, exc)
        return None
    log.warning("No translated title for %s passed the check; keeping the Norwegian title", article.slug)
    return None


def run_forever(config: dict, fetcher, summariser, store: Store, interval_seconds: int) -> None:
    log.info("Polling every %d s (Ctrl+C to stop)", interval_seconds)
    while True:
        try:
            written = run_once(config, fetcher, summariser, store)
            log.info("Run complete: %d new summaries", len(written))
        except HaltedError:
            raise
        except Exception:
            log.exception("Run failed; will try again next interval")
        if store is not None:
            refuse_if_halted(store.root)  # a pass that ended in HALT.json stops the loop now (exit 3), not after the next sleep
        time.sleep(interval_seconds)
