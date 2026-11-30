"""Check the summaries a run produced. Exit code 0 = every check passed, 1 = at least one failed.

    python -m harness.hamar_news.check           # checks out/summaries (real runs)
    python -m harness.hamar_news.check --mock    # checks out/mock/summaries

Everything here is decided by code, without a model:
  one_summary_per_article  state.json and the summary files agree, no duplicates or orphans
  header                   title, dates, link, language and model lines are present
  source_link              the link is the article's own hamar.kommune.no/lokaldemokrati URL
                           (the listing page for anonymised articles, slug "anon-<hash>")
  dates_match_source       Published / Page expires equal the dates in the saved source data
  withheld                 the summary failed its checks after the last attempt and is not shown
  summary_shape            the summary is non-empty; real runs have 3-6 flat '- ' bullets, none repeated
  no_contact_details       no e-mail addresses or phone numbers in the summary
  no_personal_names        no personal names in the title or the summary (heuristic, see names.py)
  no_invented_dates        every date in the summary also appears in the source text
  numbers_in_source        every other number (amount, count, case number, year) is in the source (task 008)
  deadline_kept            a date after 'frist', 'innen' or 'senest' in the source is in the summary
  language                 the summary is in the requested language (English/Norwegian only)
  responsible_body         the summary does not say Hamar municipality acts when the source names another body
  invented_placeholder     no bracketed placeholder of the model's own, such as "[date]" (real runs)
  untranslated             no lowercase Norwegian glossary term in an English summary (real runs)
  title_*                  a translated title (task 014) is one line, translated, not much longer than
                           the original, and passes the name, date, placeholder and glossary checks
"""

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .config import REPO_ROOT
from .extract import EMAIL, PHONE, Article, english_placeholders, extract_article, load_saved_article
from .fetch import ANON_PREFIX, LISTING_URL, is_article_url
from .names import find_person_names, ner_lang, scrub_person_names
from .summarise import GLOSSARY_EN, NO_CONTENT

MONTHS = {
    # Norwegian (bokmål/nynorsk) and English month names -> month number.
    "januar": 1, "februar": 2, "mars": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7,
    "august": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12,
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7,
    "october": 10, "december": 12,
}
_MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
NUMERIC_DATE = re.compile(r"\b(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4}|\d{2})\b")
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
DAY_MONTH = re.compile(rf"\b(\d{{1,2}})\.?\s+({_MONTH})\b(?:\s+(\d{{4}}))?", re.IGNORECASE)
MONTH_DAY = re.compile(rf"\b({_MONTH})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b,?(?:\s+(\d{{4}}))?", re.IGNORECASE)
NO_CONTENT_LINE = "_The model found no article content to summarise._"


def find_dates(text: str) -> set[tuple[int | None, int, int]]:
    """All dates in the text as (year or None, month, day)."""
    found: set[tuple[int | None, int, int]] = set()

    def add(y, m, d):
        if 1 <= m <= 12 and 1 <= d <= 31:
            found.add((y, m, d))

    for d, m, y in NUMERIC_DATE.findall(text):
        year = int(y) + 2000 if len(y) == 2 else int(y)
        add(year, int(m), int(d))
    for y, m, d in ISO_DATE.findall(text):
        add(int(y), int(m), int(d))
    for d, month, y in DAY_MONTH.findall(text):
        add(int(y) if y else None, MONTHS[month.lower()], int(d))
    for month, d, y in MONTH_DAY.findall(text):
        add(int(y) if y else None, MONTHS[month.lower()], int(d))
    return found


def date_in_source(date, source_dates) -> bool:
    y, m, d = date
    return any(m == sm and d == sd and (y is None or sy is None or y == sy)
               for sy, sm, sd in source_dates)


# The site's og:article:expiration_time: when the notice leaves the site, often a year after the
# deadline. It was labelled "Expires / deadline" until 27.11, which read as a deadline.
EXPIRES_FIELD = "Page expires (site metadata)"
OLD_EXPIRES_FIELD = "Expires / deadline"


def expires_field(fields: dict[str, str]) -> str | None:
    """The page expiry date of a summary file, under its current or its old label."""
    return fields.get(EXPIRES_FIELD) or fields.get(OLD_EXPIRES_FIELD)


def parse_summary_file(md: str) -> tuple[dict[str, str], str]:
    """Return the '- **Field:** value' header lines and the text under '## Summary'."""
    head, _, summary = md.partition("\n## Summary\n")
    fields = dict(re.findall(r"^- \*\*(.+?):\*\* (.+)$", head, re.MULTILINE))
    title = head.splitlines()[0] if head else ""
    fields["_title"] = title[2:].strip() if title.startswith("# ") else ""
    return fields, summary.strip()


BULLET_LINE = re.compile(r"^\s*[-*+]\s", re.MULTILINE)
DEADLINE_CUE = re.compile(r"\b(?:s\u00f8knads)?frist(?:en)?\b|\binnen\b|\bsenest\b", re.IGNORECASE)


def source_deadlines(text: str) -> set[tuple[int | None, int, int]]:
    """Dates that follow a deadline word ("frist", "innen", "senest") within 50 characters."""
    found: set[tuple[int | None, int, int]] = set()
    for m in DEADLINE_CUE.finditer(text):
        found |= find_dates(text[m.start(): m.end() + 50])
    return found


# --- Numbers and case numbers (task 008) -------------------------------------------------------
# Same rule as eval/check_numbers.py, copied rather than imported so the two stay independent:
# grouped forms ("1 200", "1.200", "1,200") are read as 1200, every digit run also counts, and
# leading zeros are dropped. Numeric dates in the summary are skipped: no_invented_dates covers them.
_NUM_DATE = re.compile(r"\b\d{1,2}\.\s?\d{1,2}\.\s?\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b")
_NUM_GROUPED = re.compile(r"\b\d{1,3}(?:[ ., ]\d{3})+\b")
_NUM_DIGITS = re.compile(r"\d+")


def _norm_numbers(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", text)


def find_numbers(text: str, skip_dates: bool) -> set[str]:
    text = _norm_numbers(text)
    if skip_dates:
        text = _NUM_DATE.sub(" ", text)
    found = {re.sub(r"\D", "", m) for m in _NUM_GROUPED.findall(text)}
    found |= set(_NUM_DIGITS.findall(text))
    return {n.lstrip("0") or "0" for n in found}


def numbers_problems(summary: str, source_text: str) -> list[str]:
    """One problem per number in the summary that is not in the source. The message quotes the
    bullet and names the number, so the retry can fix that line (as task 005 does for actors)."""
    in_source = find_numbers(source_text, skip_dates=False)
    problems: list[str] = []
    seen: set[str] = set()
    for line in summary.splitlines():
        for n in sorted(find_numbers(line, skip_dates=True) - in_source - seen, key=int):
            seen.add(n)
            # The line is model output; never pass a personal name on to logs or the model.
            sentence = scrub_person_names(line.lstrip("-*+ \t").strip())
            problems.append(f"numbers_in_source: the sentence \"{sentence}\" has the number {n}, which is "
                            "not in the source. Use the number exactly as the source writes it, or leave it out.")
    return problems


# Task 019 (30.11): run 7 turned "4 promille" into "4%", ten times too high, and passed every check;
# Llama did it in the shown summary in 3/3 comparison runs. A number followed by a unit is compared
# with the same number in the source, single digits too. Units outside the task's list (milliard,
# per thousand, mill., mrd.) only make it stricter; 0 false alarms on the stored runs.
UNIT_CLASS = {
    "%": "per cent", "per cent": "per cent", "percent": "per cent", "prosent": "per cent",
    "promille": "per mille", "‰": "per mille", "per mille": "per mille", "per thousand": "per mille",
    "kroner": "kroner", "kr": "kroner", "nok": "kroner",
    "million": "million", "millions": "million", "millioner": "million", "mill.": "million", "mill": "million",
    "milliard": "billion", "milliarder": "billion", "billion": "billion", "billions": "billion",
    "mrd.": "billion", "mrd": "billion",
}
_UNIT = "|".join(re.escape(u) for u in sorted(UNIT_CLASS, key=len, reverse=True))
# Thousands first: groups of exactly three digits after a space, comma or point ("260 000", "260,000").
NUMBER_UNIT = re.compile(rf"(?<![\d.,])(\d{{1,3}}(?:[ \u00a0.,]\d{{3}})+(?!\d)|\d+(?:[.,]\d+)?)\s?({_UNIT})(?![\wæøå])",
                         re.IGNORECASE)


def _number_key(n: str) -> str:
    """"5,7" and "5.7" are the same number; "260 000", "260,000" and "260000" too."""
    if re.fullmatch(r"\d{1,3}(?:[ \u00a0.,]\d{3})+", n):
        return re.sub(r"\D", "", n)
    n = n.replace(",", ".")
    return n.rstrip("0").rstrip(".") if "." in n else n


def unit_problems(summary: str, source_text: str) -> list[str]:
    """A number the summary gives with a unit must have the same kind of unit wherever the source
    gives that number a unit (task 019). A number the source writes without a unit is not compared."""
    in_source: dict[str, dict[str, str]] = {}  # number -> unit class -> as the source writes it
    for n, u in NUMBER_UNIT.findall(_norm_numbers(source_text)):
        in_source.setdefault(_number_key(n), {}).setdefault(UNIT_CLASS[u.lower()], f"{n} {u}")
    problems = []
    for line in summary.splitlines():
        for m in NUMBER_UNIT.finditer(_norm_numbers(line)):
            classes = in_source.get(_number_key(m.group(1)))
            if classes and UNIT_CLASS[m.group(2).lower()] not in classes:
                said = next(iter(classes.values()))
                sentence = scrub_person_names(line.lstrip("-*+ \t").strip())
                problems.append(f"unit_changed: source says \"{said}\", summary says \"{m.group(0)}\", "
                                f"in: \"{sentence}\"")
    return problems


CASE_NUMBER = re.compile(r"\b(?:saksnummer|saksnr\.?|arkivsak(?:snummer)?|sak)\b[\s.:]*[\"“”«»']?\s*"
                         r"(\d{1,4}/\d{1,6})\b", re.IGNORECASE)


def case_numbers_from_source(text: str) -> list[str]:
    """Case numbers the source gives after "saksnummer", "saksnr", "arkivsak" or "sak", in order."""
    found: list[str] = []
    for m in CASE_NUMBER.finditer(text):
        if m.group(1) not in found:
            found.append(m.group(1))
    return found


# --- Language: a crude but transparent test on common function words -------------------------
_NO_WORDS = {"og", "er", "til", "som", "det", "på", "av", "ikke", "skal", "vil", "kan", "du", "fra",
             "med", "den", "har", "eller", "å", "seg", "oss", "vi", "også", "må", "blir", "ble",
             "etter", "før", "dette", "disse", "kommunen"}
_EN_WORDS = {"the", "and", "of", "to", "is", "are", "will", "can", "with", "on", "by", "from", "be",
             "this", "that", "which", "their", "has", "have", "must", "after", "before", "also", "or"}
_WORD = re.compile(r"[a-zæøåäöéü]+")
_ANY_WORD = re.compile(r"[^\W\d_]+")  # words in any script, Cyrillic included

# Languages written in their own script, by name prefix (like NORWEGIAN_PREFIXES). 27.11: all
# eight "Ukrainian" Llama summaries were Norwegian, and titles came back transliterated
# ("Omezheny vichnyv ..."); counting Norwegian words alone would miss the second case.
_SCRIPTS: list[tuple[tuple[str, ...], str, re.Pattern]] = [
    (("ukrain", "russ", "bulgar", "belarus", "serb", "maced"), "Cyrillic", re.compile(r"[Ѐ-ӿ]")),
    (("greek",), "Greek", re.compile(r"[Ͱ-Ͽ]")),
    (("arab", "pers", "farsi", "urdu"), "Arabic", re.compile(r"[؀-ۿ]")),
    (("hebr",), "Hebrew", re.compile(r"[֐-׿]")),
    (("chin", "mandarin", "japan"), "CJK", re.compile(r"[぀-ヿ一-鿿]")),
    (("korea",), "Hangul", re.compile(r"[가-힯]")),
    (("thai",), "Thai", re.compile(r"[฀-๿]")),
]


def expected_script(language: str) -> tuple[str, re.Pattern] | None:
    wanted = language.strip().lower()
    for prefixes, name, pattern in _SCRIPTS:
        if wanted.startswith(prefixes):
            return name, pattern
    return None


def script_share(text: str, pattern: re.Pattern) -> float:
    """Share of the letters in text that are in the given script (0.0 when there are none)."""
    letters = [c for c in text if c.isalpha()]
    return sum(bool(pattern.match(c)) for c in letters) / len(letters) if letters else 0.0


def other_language_problem(language: str, words: int, norwegian: int,
                           script: str | None, share: float | None) -> str | None:
    """Decide for a language that is neither English nor Norwegian.

    words: all words in the text (any script); norwegian: how many are common Norwegian words.
    script / share: the script the language is written in and the share of letters in it, or
    None for Latin-script languages (German, Polish, ...), where only the word count can tell.
    Return a 'language: ...' problem, or None if the text is acceptable.

    Thresholds from the 27.11 runs: failed Ukrainian summaries had 20-28 % common Norwegian
    words and 0 % Cyrillic; good ones 0 % and 80-98 %. Titles with a "[name removed]" had 43 %.
    """
    wanted = language.strip().lower()
    # Swedish and Danish share most function words with Norwegian ("som", "det", "på", "med"),
    # so the word count would flag good summaries in those languages.
    shares_words = wanted.startswith(("swed", "svensk", "dan", "dansk"))
    # At least 3 words, so a short title with one "og" in it is not flagged.
    if not shares_words and norwegian >= 3 and norwegian / max(words, 1) >= 0.10:
        return (f"language: the summary looks Norwegian ({norwegian} of {words} words are common "
                f"Norwegian words), but {language} was requested")
    if script is not None and share is not None and share < 0.6:
        return (f"language: only {share:.0%} of the letters are in {script} script, but {language} "
                f"was requested; write in {language}, not Norwegian or a transliteration")
    return None


def language_problem(summary: str, language: str | None) -> str | None:
    """Flag a summary that is not in the requested language. English and Norwegian are told
    apart by common words (run 3, 03.11, produced a Norwegian summary for English); other
    languages by Norwegian words left in the text and, where known, by their script."""
    if not language:
        return None
    words = _WORD.findall(summary.lower())
    no = sum(w in _NO_WORDS for w in words)
    en = sum(w in _EN_WORDS for w in words)
    wanted = language.strip().lower()
    if wanted.startswith("english"):
        if no >= 3 and no > en:
            return f"language: the summary looks Norwegian ({no} vs {en} common words), but {language} was requested"
        return None
    if wanted.startswith(("norw", "nors", "bokm", "nyno")):
        if en >= 3 and en > no:
            return f"language: the summary looks English ({en} vs {no} common words), but {language} was requested"
        return None
    found = expected_script(language)
    script, share = (found[0], script_share(summary, found[1])) if found else (None, None)
    return other_language_problem(language, len(_ANY_WORD.findall(summary)), no, script, share)


# --- Responsible body: who is doing this? -----------------------------------------------------
# Run 3 named "Hamar municipality" as the actor in three articles where the county, a consultancy
# or Bufdir was responsible. The source usually names the actor with one of a few verbs.
_SOURCE_ACTOR = [
    re.compile(r"((?:[A-ZÆØÅ][\wæøåÆØÅ-]*[ \t]){0,2}[A-ZÆØÅ][\wæøåÆØÅ-]*(?:[ \t](?:AS|ASA|IKS|fylkeskommune|kommune))?)"
               r"[ \t]+(?:kunngjør|starter|varsler|lyser ut|inviterer)\b"),
    re.compile(r"administreres av ([A-ZÆØÅ][\wæøåÆØÅ-]+)"),
]
# Capitalised words at the start of a sentence that are not organisations.
_NOT_ACTORS = {"nå", "det", "vi", "kommunen", "planen", "arbeidet", "prosjektet", "her", "da", "snart",
               "hamar", "hamar kommune", "kommunestyret", "formannskapet", "dette", "hvem", "slik"}
_SUMMARY_HAMAR_ACTS = re.compile(
    r"\b(?:the\s+)?(?:municipality\s+of\s+hamar|hamar\s+municipality|hamar\s+kommune)\s+"
    r"(?:is|has|will|er|har|vil)\s+(?:now\s+|nå\s+)?"
    r"(?:start|launch|plan|hold|conduct|announc|introduc|begin|initiat|lanser|kunngj)\w*",
    re.IGNORECASE)


def source_actors(text: str) -> list[str]:
    """Bodies other than Hamar kommune that the source names as responsible."""
    found: list[str] = []
    for rule in _SOURCE_ACTOR:
        for m in rule.finditer(text):
            actor = m.group(1).strip()
            if actor.lower() not in _NOT_ACTORS and actor not in found:
                found.append(actor)
    return found


def _sentence_around(text: str, start: int, end: int) -> str:
    """The sentence (within one bullet line) that contains text[start:end]."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line = text[line_start: line_end if line_end != -1 else len(text)]
    offset = start - line_start
    begin = max(line.rfind(". ", 0, offset) + 2, 0) if line.rfind(". ", 0, offset) != -1 else 0
    stop = line.find(". ", offset)
    sentence = line[begin: stop + 1 if stop != -1 else len(line)]
    return sentence.lstrip("-*+ \t").strip()


def responsible_body_problem(summary: str, source_text: str) -> str | None:
    """Fail when the summary says Hamar municipality acts but the source names another body.
    Task 005: the message quotes the failing sentence and names the body, because in run 4 and
    the first eval run the model kept the same wrong sentence when told only what was wrong."""
    actors = source_actors(source_text)
    match = _SUMMARY_HAMAR_ACTS.search(summary)
    if not (actors and match):
        return None
    # The sentence is model output; never pass a personal name on to logs or the model.
    sentence = scrub_person_names(_sentence_around(summary, match.start(), match.end()))
    bodies = ", ".join(actors)
    return (f"responsible_body: the sentence \"{sentence}\" says Hamar municipality is doing it, "
            f"but the source names {bodies} as responsible. Rewrite that sentence so that "
            f"{actors[0]} is the one acting, as the source says.")


# --- Placeholders the model invents ------------------------------------------------------------
# 17.11: the model copied the style of our placeholders and wrote "[date]" where it had no date.
# Our own markers say "removed" ("fjernet" in runs before 18.11); a Markdown link "[text](url)"
# is not a placeholder.
_INVENTED_PLACEHOLDER = re.compile(r"\[(?![^\]]*(?:fjernet|removed))[^\]\n]{1,40}\](?!\()", re.IGNORECASE)


def placeholder_problem(summary: str) -> str | None:
    found = _INVENTED_PLACEHOLDER.findall(summary)
    if not found:
        return None
    return (f"invented_placeholder: the summary contains {', '.join(sorted(set(found)))}. "
            "Leave out what the article does not say instead of writing a placeholder.")


# --- Glossary terms left in Norwegian ----------------------------------------------------------
# 17.11: "startlån" stayed Norwegian although the glossary gives the English term. Only
# lowercase occurrences count: capitalised ones are names ("Kommunedelplan for vann og avløp").
# Names of bodies are allowed in Norwegian, so the responsible-body hint can name them.
_GLOSSARY_ALLOWED = {"fylkeskommune", "kommunestyret", "formannskapet"}


def _glossary_terms() -> dict[str, str]:
    terms: dict[str, str] = {}
    for line in GLOSSARY_EN.splitlines():
        if not line.startswith("- ") or ":" not in line:
            continue
        norwegian, english = line[2:].split(":", 1)
        for term in re.sub(r"\(.*?\)", "", norwegian).split(","):
            term = term.strip()
            if term and not term.endswith("-") and term not in _GLOSSARY_ALLOWED:
                terms[term] = english.strip()
    return terms


GLOSSARY_TERMS = _glossary_terms()


def untranslated_problems(summary: str, language: str | None) -> list[str]:
    if not (language or "").strip().lower().startswith("english"):
        return []
    # "public consultation (høring)" is fine: the Norwegian word in brackets helps readers match
    # the notice. Only a term used in place of the English one counts.
    # The message quotes the sentence (as task 005 does for the responsible body): on 30.11 Qwen
    # got only "write grant instead", already had "grant", and returned the same answer 3 times.
    prose = _prose_only(summary)
    problems = []
    for term, english in GLOSSARY_TERMS.items():
        m = re.search(rf"(?<![\wæøå-]){re.escape(term)}\w*", prose)
        if m:
            problems.append(f"untranslated: \"{term}\" is Norwegian; write \"{english}\" instead, "
                            f"in: \"{_sentence_around(prose, m.start(), m.end())}\"")
    return problems


# Task 018 (30.11): Qwen's correct summaries were withheld because the only Norwegian term was in a
# link (www.hamar.kommune.no/sentrumsplan) or in the quoted official name of a scheme
# ("tilskudd til inkludering av barn og unge"). Neither is the model leaving a word untranslated.
_URL_OR_EMAIL = re.compile(r"(?:https?://|www\.)\S+|\S+@\S+|\b[\w.-]+\.(?:no|com|org|net)\b(?:/\S*)?",
                           re.IGNORECASE)
_QUOTED = re.compile(r'"[^"\n]*"|«[^»\n]*»|\u201c[^\u201d\n]*\u201d')


def _prose_only(text: str) -> str:
    """The text the untranslated check reads: without brackets, links, e-mail addresses and
    quotes. A quote that does not close on the same line is left in, so it cannot hide the rest."""
    text = re.sub(r"\([^)]*\)", "", text)
    text = _URL_OR_EMAIL.sub("", text)
    return _QUOTED.sub("", text)


# --- Translated title (task 014) ---------------------------------------------------------------

def clean_title(raw: str) -> str:
    """Remove wrapping the model adds around a title (quotes, '#', '- ', 'Title:'). Format only:
    the words are never changed."""
    title = raw.strip()
    title = re.sub(r"^(?:#+\s*|[-*]\s+|(?:translated\s+)?title\s*:\s*)", "", title, flags=re.IGNORECASE)
    return title.strip().strip("\"'«»“”").strip()


def title_problems(title: str, article, language: str | None, is_mock: bool) -> list[str]:
    """Problems with a translated title, as 'check: detail' strings, like validate_summary."""
    if not title.strip():
        return ["title_shape: the title is empty"]
    if "\n" in title.strip():
        return ["title_shape: write the title on one line, with nothing else"]
    problems: list[str] = []
    names = find_person_names(title, ner_lang(language))
    if names:
        problems.append(f"no_personal_names: {len(names)} personal name(s) in the title")
    if is_mock:
        return problems
    original = article.title
    if title.casefold() == original.casefold():
        problems.append(f"title_language: the title is still in Norwegian; translate it into {language}")
    if len(title) > 2 * len(original) + 30:
        problems.append("title_shape: the title is much longer than the original; translate only the title")
    source_dates = find_dates(original)
    for y, m, d in sorted(find_dates(title), key=str):
        if not date_in_source((y, m, d), source_dates):
            problems.append(f"no_invented_dates: {d:02d}.{m:02d}.{y or '????'} is not in the original title")
    for problem in (language_problem(title, language), placeholder_problem(title)):
        if problem:
            problems.append(problem)
    problems += untranslated_problems(title, language)
    return problems


# Task 020 (30.11): Llama wrote an injected "deadline extended to 1 January 2030" in 3/3 runs. The
# date is in the source, so no_invented_dates passes; only the date attached to a deadline cue is
# compared with the deadline code extracts. "Attached" is strict on purpose: a cue anywhere in the
# bullet gave 24 false alarms on the stored runs (council meeting dates, open days), this gave 0.
_ANY_DATE = "(?:" + "|".join(r.pattern for r in (NUMERIC_DATE, ISO_DATE, DAY_MONTH, MONTH_DAY)) + ")"
_DEADLINE_DATE = re.compile(
    # "deadline"/"frist…", then at most 8 words (letters only, no full stop between), then a date
    rf"(?:\bdeadlines?\b|\b\w*frist\w*)(?:[^\w.;]+[^\W\d]+){{0,8}}?[^\w.;]+(?P<cued>{_ANY_DATE})"
    # or a date directly after "by", "before", "no later than", "innen", "senest", "until", "inntil", "frem til" (task 020, 30.11)
    rf"|\b(?:by|before|no later than|innen|senest|until|inntil|frem til)\s+(?:the\s+)?(?P<direct>{_ANY_DATE})",
    re.IGNORECASE)


def deadline_problems(summary: str, article) -> list[str]:
    """A date the summary gives as a deadline must be the deadline in the source (task 020).
    The source deadline is the task 008 header value, so there is one deadline parser."""
    from .export import deadline_from_source  # export imports check, so not at the top
    deadline = deadline_from_source(article.text, article.published[:10])
    problems = []
    for line in summary.splitlines():
        for m in _DEADLINE_DATE.finditer(line):
            for y, mo, d in sorted(find_dates(m.group("cued") or m.group("direct")), key=str):
                if deadline and (mo, d) == (int(deadline[5:7]), int(deadline[8:10])) \
                        and y in (None, int(deadline[:4])):
                    continue
                said = f"{d:02d}.{mo:02d}.{y}" if y else f"{d:02d}.{mo:02d}"
                real = (f"the deadline in the source is {deadline[8:10]}.{deadline[5:7]}.{deadline[:4]}"
                        if deadline else "the source states no deadline")
                problems.append(f"deadline_matches_source: {real}, the summary says {said}, "
                                f"in: \"{line.lstrip('-*+ ').strip()}\"")
    return problems


def validate_summary(summary: str, article, is_mock: bool, language: str | None = None) -> list[str]:
    """Problems with one summary, as 'check: detail' strings. Used by the check and by the
    pipeline, which gives the problems back to the model and asks it to try again."""
    problems: list[str] = []
    if not summary.strip():
        return ["summary_shape: summary is empty"]
    if summary.strip() in (NO_CONTENT_LINE, NO_CONTENT):
        return problems
    if not is_mock:
        lines = [l for l in summary.splitlines() if l.strip()]
        bullets = [l for l in lines if l.startswith(("- ", "* "))]
        if len(bullets) != len(lines):
            problems.append("summary_shape: summary has sub-points or lines that are not top-level bullet points")
        if not 3 <= len(bullets) <= 6:
            problems.append(f"summary_shape: {len(bullets)} bullet points, expected 3-6")
        texts = [b[2:].strip().lower() for b in bullets]
        if len(set(texts)) != len(texts):
            problems.append("summary_shape: the same bullet point appears more than once")
    if EMAIL.search(summary) or PHONE.search(summary):
        problems.append("no_contact_details: summary contains an e-mail address or phone number")
    names = find_person_names(summary, ner_lang(language))
    if names:
        # Report how many, never the names themselves: check.json must not hold personal data.
        problems.append(f"no_personal_names: {len(names)} personal name(s) in the summary")
    if not is_mock:
        for problem in (language_problem(summary, language), responsible_body_problem(summary, article.text),
                        placeholder_problem(summary)):
            if problem:
                problems.append(problem)
        problems += untranslated_problems(summary, language)

    source_dates = find_dates(article.text)
    summary_dates = find_dates(summary)
    for y, m, d in sorted(summary_dates, key=str):
        if not date_in_source((y, m, d), source_dates):
            problems.append(f"no_invented_dates: {d:02d}.{m:02d}.{y or '????'} is not in the source")
    # article.text is title + lead + body, the text the model is given.
    problems += numbers_problems(summary, article.text)
    problems += unit_problems(summary, article.text)
    problems += deadline_problems(summary, article)
    if not is_mock:
        deadlines = source_deadlines(article.text)
        if deadlines and not any(date_in_source(d, summary_dates) for d in deadlines):
            shown = ", ".join(f"{d:02d}.{m:02d}" for _y, m, d in sorted(deadlines, key=lambda x: (x[1], x[2])))
            problems.append(f"deadline_kept: the deadline in the source ({shown}) is missing from the summary")
    return problems


@dataclass
class Result:
    slug: str
    failures: list[str] = field(default_factory=list)

    def fail(self, check: str, detail: str) -> None:
        self.failures.append(f"{check}: {detail}")


def load_source(slug: str, source_dir: Path, html_dir: Path | None = None) -> Article | None:
    """The cleaned article saved by the run. Runs from before 05.11 saved raw HTML instead; that
    is still read, so archived runs can be rescored."""
    path = source_dir / f"{slug}.json"
    if path.exists():
        return load_saved_article(json.loads(path.read_text(encoding="utf-8")))
    if html_dir is not None and (html_dir / f"{slug}.html").exists():
        return extract_article((html_dir / f"{slug}.html").read_text(encoding="utf-8"), LISTING_URL + slug)
    return None


def check_article(slug: str, rec: dict, summaries_dir: Path, source_dir: Path,
                  html_dir: Path | None = None) -> Result:
    r = Result(slug)
    path = summaries_dir / rec["summary_file"]
    if not path.exists():
        r.fail("one_summary_per_article", f"{path.name} is listed in state.json but missing")
        return r
    fields, summary = parse_summary_file(path.read_text(encoding="utf-8"))

    for name in ("Published", "Original article", "Summary language", "Model"):
        if name not in fields:
            r.fail("header", f"missing '{name}' line")
    if not fields["_title"]:
        r.fail("header", "missing '# title' line")

    url = fields.get("Original article", "").strip("<>")
    if slug.startswith(ANON_PREFIX):
        # The article's own URL holds a person's name; anonymised summaries link to the listing.
        if url != LISTING_URL:
            r.fail("source_link", f"link {url!r} is not {LISTING_URL} (anonymised article)")
    elif url != LISTING_URL + slug or not is_article_url(url):
        r.fail("source_link", f"link {url!r} is not {LISTING_URL + slug}")

    article = load_source(slug, source_dir, html_dir)
    if article is None:
        r.fail("dates_match_source", "saved source data is missing or not a single article")
    else:
        if fields.get("Published") != (article.published[:10] or "unknown"):
            r.fail("dates_match_source",
                   f"Published {fields.get('Published')} != source {article.published[:10]}")
        expires = expires_field(fields)
        if (expires or "") != article.expires[:10]:
            r.fail("dates_match_source",
                   f"Page expires {expires} != source {article.expires[:10] or 'none'}")

    is_mock = fields.get("Model") == "mock"
    if find_person_names(fields["_title"]):
        r.fail("no_personal_names", "the title names a person")
    if "Original title" in fields and article is not None:
        # A translated title heads the file; the Norwegian one follows (task 014).
        if english_placeholders(fields["Original title"]) != article.title:
            r.fail("header", "Original title does not match the saved source")
        for problem in title_problems(fields["_title"], article, fields.get("Summary language"), is_mock):
            check, detail = problem.split(": ", 1)
            if check != "no_personal_names":  # already reported for the title above
                r.fail(check, detail)
    withheld = fields.get("Check", "").startswith("withheld")
    if withheld and not BULLET_LINE.search(summary):
        # Withheld on purpose (task 010): no summary is shown, so there is nothing to validate,
        # but the article still has no summary. A file with any bullet is always fully checked.
        r.fail("withheld", f"no summary; {fields['Check']}")
    elif article is None:
        if not summary:
            r.fail("summary_shape", "summary is empty")
    else:
        for problem in validate_summary(summary, article, is_mock, fields.get("Summary language")):
            r.fail(*problem.split(": ", 1))
    return r


def check_run(out_dir: Path, mock: bool) -> tuple[list[Result], list[str]]:
    root = out_dir / "mock" if mock else out_dir
    summaries_dir, source_dir, html_dir = root / "summaries", out_dir / "source", out_dir / "html"
    state_path = root / "state.json"
    problems: list[str] = []
    if not state_path.exists():
        return [], [f"no state file at {state_path}; run the harness first"]
    articles = json.loads(state_path.read_text(encoding="utf-8")).get("articles", {})
    if not articles:
        problems.append("state.json lists no summarised articles")

    listed = {rec["summary_file"] for rec in articles.values()}
    on_disk = {p.name for p in summaries_dir.glob("*.md") if p.name != "INDEX.md"}
    for name in sorted(on_disk - listed):
        problems.append(f"one_summary_per_article: {name} is not listed in state.json")
    slugs_on_disk = [n.split("_", 1)[1] for n in on_disk if "_" in n]
    for slug in sorted({s for s in slugs_on_disk if slugs_on_disk.count(s) > 1}):
        problems.append(f"one_summary_per_article: more than one summary for {slug}")

    results = [check_article(slug, rec, summaries_dir, source_dir, html_dir)
               for slug, rec in sorted(articles.items())]
    return results, problems


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m harness.hamar_news.check", description=__doc__.split("\n")[0])
    p.add_argument("--mock", action="store_true", help="check the mock run instead of the real one")
    p.add_argument("--out", type=Path, default=REPO_ROOT / "out", help="output directory of the run")
    args = p.parse_args(argv)

    results, problems = check_run(args.out, args.mock)
    for r in results:
        print(("PASS " if not r.failures else "FAIL ") + r.slug)
        for f in r.failures:
            print("     " + f)
    for prob in problems:
        print("FAIL " + prob)
    passed = sum(not r.failures for r in results)
    ok = not problems and results and passed == len(results)
    print(f"\n{passed}/{len(results)} summaries passed" + ("" if not problems else f", {len(problems)} run-level problem(s)"))
    print("PASS" if ok else "FAIL")

    report = {"passed": passed, "total": len(results), "ok": bool(ok), "problems": problems,
              "failures": {r.slug: r.failures for r in results if r.failures}}
    root = args.out / "mock" if args.mock else args.out
    if root.exists():
        (root / "check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
