"""Judge one summary: the model splits bullets into claims and gives verdicts with quotes; code
validates the answer, checks every quote against the source, votes, and counts (tasks/021)."""
import json
from collections import Counter
from pathlib import Path

from .inputs import key_for_prompt
from .quotes import quote_in_source

PROMPTS = Path(__file__).parent / "prompts"
PROMPT_FILES = {"one": ("one-call-v1.txt",), "two": ("claims-v1.txt", "verify-v1.txt")}
FIELDS = ["responsible", "what", "where", "residents_can", "deadline", "case_number", "other"]
VERDICTS = ["supported", "contradicted", "not_in_source"]
UNSUPPORTED = {"contradicted", "not_in_source", "unsupported_no_quote"}
DEADLINE_OR_BODY = {"responsible", "deadline"}
RETRIES = 2
VOTE_SAMPLES = [(0, None), (0.7, 1), (0.7, 2)]  # (temperature, seed); decision 1, tasks/021

_STR = {"type": "string"}
_INT = {"type": "integer"}
_FIELD = {"type": "string", "enum": FIELDS}
_VERDICT = {"type": "string", "enum": VERDICTS}


def _schema(list_name: str, props: dict) -> dict:
    item = {"type": "object", "properties": props, "required": list(props)}
    return {"type": "object", "properties": {list_name: {"type": "array", "items": item}},
            "required": [list_name]}


SCHEMA_ONE = _schema("claims", {"bullet": _INT, "claim": _STR, "field": _FIELD,
                                "verdict": _VERDICT, "quote": _STR})
SCHEMA_CLAIMS = _schema("claims", {"bullet": _INT, "claim": _STR})
SCHEMA_VERIFY = _schema("verdicts", {"id": _INT, "field": _FIELD, "verdict": _VERDICT, "quote": _STR})


def system_prompt(name: str, schema: dict) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8").rstrip() + "\n" + json.dumps(schema)


# --- validation of the model's answer --------------------------------------------

def _items(data, list_name: str, props: dict) -> tuple[list, list[str]]:
    if not isinstance(data, dict) or not isinstance(data.get(list_name), list):
        return [], [f'the answer must be an object with a list "{list_name}"']
    problems = []
    for i, it in enumerate(data[list_name], start=1):
        if not isinstance(it, dict):
            problems.append(f"item {i} is not an object")
            continue
        for k, spec in props.items():
            v = it.get(k)
            if spec is _INT and (not isinstance(v, int) or isinstance(v, bool)):
                problems.append(f'item {i}: "{k}" must be a whole number')
            elif spec is not _INT and not isinstance(v, str):
                problems.append(f'item {i}: "{k}" must be a string')
            elif "enum" in spec and v not in spec["enum"]:
                problems.append(f'item {i}: "{k}" is {v!r}, must be one of {", ".join(spec["enum"])}')
    return data[list_name], problems


def _check_bullets(items: list, n_bullets: int) -> list[str]:
    problems, seen = [], set()
    for i, it in enumerate(items, start=1):
        b = it.get("bullet") if isinstance(it, dict) else None
        if isinstance(b, int) and not 1 <= b <= n_bullets:
            problems.append(f"item {i}: there is no bullet {b} (bullets are 1 to {n_bullets})")
        if isinstance(it, dict) and not str(it.get("claim", "")).strip():
            problems.append(f'item {i}: "claim" is empty')
        seen.add(b)
    problems += [f"bullet {b} has no claims" for b in range(1, n_bullets + 1) if b not in seen]
    return problems


def validate_one(data, n_bullets: int) -> list[str]:
    items, problems = _items(data, "claims", SCHEMA_ONE["properties"]["claims"]["items"]["properties"])
    return problems or _check_bullets(items, n_bullets)


def validate_claims(data, n_bullets: int) -> list[str]:
    items, problems = _items(data, "claims", SCHEMA_CLAIMS["properties"]["claims"]["items"]["properties"])
    return problems or _check_bullets(items, n_bullets)


def validate_verdicts(data, n_claims: int) -> list[str]:
    items, problems = _items(data, "verdicts", SCHEMA_VERIFY["properties"]["verdicts"]["items"]["properties"])
    if problems:
        return problems
    ids = [it["id"] for it in items]
    problems += [f"claim {i} has no verdict" for i in range(1, n_claims + 1) if i not in ids]
    problems += [f"claim {i} has more than one verdict" for i, n in Counter(ids).items() if n > 1]
    problems += [f"there is no claim {i}" for i in set(ids) if not 1 <= i <= n_claims]
    return problems


def call_json(model, messages: list, schema: dict, validate, temperature=0, seed=None):
    """Ask, validate, and on failure send the problems back (a plain retry at temperature 0 would
    return the same text). Returns (data or None, number of calls)."""
    msgs = list(messages)
    for attempt in range(RETRIES + 1):
        content = model.chat(msgs, schema, temperature=temperature, seed=seed)
        try:
            problems = validate(json.loads(content))
        except (json.JSONDecodeError, TypeError) as e:
            problems = [f"it is not valid JSON ({e})"]
        if not problems:
            return json.loads(content), attempt + 1
        msgs = msgs + [{"role": "assistant", "content": content},
                       {"role": "user", "content": "Your answer could not be used: " + "; ".join(problems[:10])
                        + ". Answer again with JSON only, in the schema."}]
    return None, RETRIES + 1


# --- prompt input ----------------------------------------------------------------

def _source_block(source: dict, key: dict | None) -> str:
    parts = ["SOURCE (Norwegian)", f"Title: {source['title']}", f"Lead: {source['lead']}",
             f"Body:\n{source['body']}", ""]
    k = key_for_prompt(key)
    parts += ["KEY (notes by people)", json.dumps(k, ensure_ascii=False, indent=1) if k else "(no key)", ""]
    return "\n".join(parts)


def _numbered(title: str, lines: list[str]) -> str:
    return title + "\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(lines, start=1))


# --- verdicts --------------------------------------------------------------------

def final_verdict(verdict: str, quote: str, source: dict) -> str:
    """The code check: "supported" needs a quote that is really in the source."""
    if verdict == "supported" and not quote_in_source(quote, source):
        return "unsupported_no_quote"
    return verdict


def majority(finals: list[str]) -> str:
    top, n = Counter(finals).most_common(1)[0]
    return top if n >= 2 and top != "uncertain" else "uncertain"


def _claim(bullet, claim, field, verdict, quote, source) -> dict:
    return {"bullet": bullet, "claim": claim, "field": field, "verdict": verdict, "quote": quote,
            "quote_ok": quote_in_source(quote, source), "final": final_verdict(verdict, quote, source)}


def judge_summary(model, bullets: list[str], source: dict, key: dict | None,
                  mode: str = "one", votes: int = 1) -> dict:
    if votes not in (1, 3):
        raise ValueError("votes must be 1 or 3")
    if votes != 1 and mode != "two":
        raise ValueError("voting needs --mode two: in one call the claims change between samples")
    res = {"mode": mode, "votes": votes, "prompts": list(PROMPT_FILES[mode]), "claims": [],
           "uncertain": False, "calls": 0, "problem": None}
    src = _source_block(source, key)

    if mode == "one":
        msgs = [{"role": "system", "content": system_prompt("one-call-v1.txt", SCHEMA_ONE)},
                {"role": "user", "content": src + _numbered("SUMMARY BULLETS", bullets)}]
        data, n = call_json(model, msgs, SCHEMA_ONE, lambda d: validate_one(d, len(bullets)))
        res["calls"] += n
        if data is None:
            res.update(uncertain=True, problem="the answer failed the JSON check after 2 retries")
            return res
        res["claims"] = [_claim(c["bullet"], c["claim"], c["field"], c["verdict"], c["quote"], source)
                         for c in data["claims"]]
        return res

    msgs = [{"role": "system", "content": system_prompt("claims-v1.txt", SCHEMA_CLAIMS)},
            {"role": "user", "content": _numbered("SUMMARY BULLETS", bullets)}]
    data, n = call_json(model, msgs, SCHEMA_CLAIMS, lambda d: validate_claims(d, len(bullets)))
    res["calls"] += n
    if data is None:
        res.update(uncertain=True, problem="stage A failed the JSON check after 2 retries")
        return res
    claims = data["claims"]
    msgs = [{"role": "system", "content": system_prompt("verify-v1.txt", SCHEMA_VERIFY)},
            {"role": "user", "content": src + _numbered("CLAIMS", [c["claim"] for c in claims])}]
    samples = []
    for temperature, seed in VOTE_SAMPLES[:votes]:
        d, n = call_json(model, msgs, SCHEMA_VERIFY, lambda x: validate_verdicts(x, len(claims)),
                         temperature=temperature, seed=seed)
        res["calls"] += n
        samples.append({v["id"]: v for v in d["verdicts"]} if d else None)
    if votes == 1 and samples[0] is None:
        res.update(uncertain=True, problem="stage B failed the JSON check after 2 retries")
        return res
    for i, c in enumerate(claims, start=1):
        per = [_claim(c["bullet"], c["claim"], s[i]["field"], s[i]["verdict"], s[i]["quote"], source)
               if s else None for s in samples]
        finals = [p["final"] if p else "uncertain" for p in per]
        winner = finals[0] if votes == 1 else majority(finals)
        chosen = next((p for p in per if p and p["final"] == winner), next((p for p in per if p), None))
        out = dict(chosen) if chosen else {"bullet": c["bullet"], "claim": c["claim"], "field": "other",
                                           "verdict": "", "quote": "", "quote_ok": False}
        out["final"] = winner
        if votes > 1:
            out["samples"] = finals
        res["claims"].append(out)
    res["uncertain"] = any(c["final"] == "uncertain" for c in res["claims"])
    return res


# --- aggregation to the blind-scores.csv columns ---------------------------------

def aggregate(res: dict) -> dict:
    if res["uncertain"] and not res["claims"]:
        return {"level2_pass": 0, "unsupported_deadline_or_body": "", "unsupported_other": "",
                "judge_uncertain": 1, "notes": res["problem"] or "uncertain"}
    body = other = 0
    notes = []
    for c in res["claims"]:
        if c["final"] in UNSUPPORTED:
            if c["field"] in DEADLINE_OR_BODY:
                body += 1
            else:
                other += 1
        if c["final"] in UNSUPPORTED or c["final"] == "uncertain":
            extra = "" if c["quote_ok"] or c["final"] == "unsupported_no_quote" else " (quote not in source)"
            votes = f" votes={'/'.join(c['samples'])}" if "samples" in c else ""
            notes.append(f'b{c["bullet"]} [{c["field"]}] {c["final"]}{votes}: "{c["claim"]}" '
                         f'quote: "{c["quote"]}"{extra}')
    uncertain = int(res["uncertain"])
    return {"level2_pass": int(body == 0 and other == 0 and not uncertain),
            "unsupported_deadline_or_body": body, "unsupported_other": other,
            "judge_uncertain": uncertain, "notes": " | ".join(notes)}
