"""Offline tests for judge.compare and the judge.run command line (task 021), with a mock model."""

import csv
import json

from judge import compare, run

HAND_COLS = ["blind_id", "article", "level2_pass", "unsupported_deadline_or_body", "unsupported_other", "notes"]
JUDGE_COLS = run.COLUMNS


def write(path, cols, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows([dict(zip(cols, r)) for r in rows])
    return path


def test_compare_confusion_recall_precision_and_uncertain(tmp_path, capsys):
    hand = write(tmp_path / "hand.csv", HAND_COLS, [
        ("a", "x", "0", "1", "0", "wrong body"),   # hand error (body); judge finds it
        ("b", "x", "0", "0", "1", "wrong other"),  # hand error (other); judge misses it
        ("c", "y", "1", "0", "0", ""),             # hand ok; judge flags (false alarm)
        ("d", "y", "1", "0", "0", ""),             # hand ok; judge ok
        ("e", "y", "", "", "", ""),                # not hand-scored: left out
        ("f", "y", "0", "1", "0", ""),             # hand error; judge uncertain: counted apart
    ])
    judge = write(tmp_path / "judge.csv", JUDGE_COLS, [
        ("a", "x", "0", "2", "0", "0", "n"), ("b", "x", "1", "0", "0", "0", ""),
        ("c", "y", "0", "0", "1", "0", "n"), ("d", "y", "1", "0", "0", "0", ""),
        ("e", "y", "0", "1", "0", "0", "n"), ("f", "y", "0", "", "", "1", "bad json"),
    ])
    m = compare.compare(compare.read(hand), compare.read(judge))
    assert m["n_hand"] == 5 and m["n_compared"] == 4 and m["n_uncertain"] == 1
    lv = m["columns"]["error (level2_pass = 0)"]
    assert (lv["tp"], lv["fn"], lv["fp"], lv["tn"]) == (1, 1, 1, 1)
    assert lv["recall"] == 0.5 and lv["precision"] == 0.5
    body = m["columns"]["unsupported_deadline_or_body"]
    assert (body["tp"], body["fn"], body["fp"], body["tn"]) == (1, 0, 0, 3)
    assert compare.main(["--hand", str(hand), "--judge", str(judge)]) == 0
    out = capsys.readouterr().out
    assert "recall" in out.lower() and "precision" in out.lower() and "uncertain: 1" in out.lower()


def test_compare_ids_restricts_and_reports_missing(tmp_path, capsys):
    hand = write(tmp_path / "hand.csv", HAND_COLS, [("a", "x", "1", "0", "0", ""), ("b", "x", "0", "1", "0", "")])
    judge = write(tmp_path / "judge.csv", JUDGE_COLS, [("a", "x", "1", "0", "0", "0", ""),
                                                       ("b", "x", "0", "1", "0", "0", "")])
    ids = tmp_path / "ids.txt"
    ids.write_text("a\nzz\n", encoding="utf-8")
    m = compare.compare(compare.read(hand), compare.read(judge), ids=compare.read_ids(ids))
    assert m["n_compared"] == 1 and m["not_hand_scored"] == ["zz"]


def test_compare_per_model_with_key(tmp_path, capsys):
    hand = write(tmp_path / "hand.csv", HAND_COLS, [("a", "x", "0", "1", "0", ""), ("b", "x", "1", "0", "0", "")])
    judge = write(tmp_path / "judge.csv", JUDGE_COLS, [
        ("a", "x", "0", "1", "0", "0", ""), ("b", "x", "1", "0", "0", "0", ""),
        ("c", "x", "0", "0", "1", "0", ""), ("d", "x", "1", "0", "0", "0", "")])
    key = tmp_path / "key.json"
    key.write_text(json.dumps({"a": {"run": "small-1", "arm": "small", "model": "m-small", "article": "x"},
                               "b": {"run": "large-1", "arm": "large", "model": "m-large", "article": "x"},
                               "c": {"run": "small-1", "arm": "small", "model": "m-small", "article": "x"},
                               "d": {"run": "large-1", "arm": "large", "model": "m-large", "article": "x"}}))
    assert compare.main(["--hand", str(hand), "--judge", str(judge), "--key", str(key)]) == 0
    out = capsys.readouterr().out
    assert "m-small" in out and "m-large" in out


def test_compare_lists_judge_errors_hand_missed_separately(tmp_path, capsys):
    hand = write(tmp_path / "hand.csv", HAND_COLS, [("c", "y", "1", "0", "0", "")])
    judge = write(tmp_path / "judge.csv", JUDGE_COLS, [("c", "y", "0", "0", "1", "0", 'b2 [what] contradicted: "X"')])
    compare.main(["--hand", str(hand), "--judge", str(judge)])
    out = capsys.readouterr().out
    assert "not found by hand" in out.lower() and 'contradicted: "X"' in out


# --- judge.run end to end with the mock -----------------------------------------

class Mock:
    def chat(self, messages, schema, temperature=0.0, seed=None):
        n = messages[-1]["content"].count("\n", messages[-1]["content"].index("SUMMARY BULLETS"))
        return json.dumps({"claims": [{"bullet": i, "claim": f"c{i}", "field": "responsible",
                                       "verdict": "contradicted", "quote": ""} for i in range(1, n + 1)]})


def test_run_blind_folder_writes_judge_scores_csv(tmp_path):
    blind = tmp_path / "cmp" / "blind"
    blind.mkdir(parents=True)
    src = tmp_path / "cmp" / "small-1" / "source"
    src.mkdir(parents=True)
    (src / "sok.json").write_text(json.dumps({"title": "Søk", "lead": "Kommunen rangerer søknadene.",
                                              "body": "Tekst."}), encoding="utf-8")
    head = "# T\n\n- **Original title:** Søk\n- **Original article:** <https://www.hamar.kommune.no/lokaldemokrati/sok>\n\n## Summary\n\n"
    (blind / "id1.md").write_text(head + "- One.\n- Two.\n", encoding="utf-8")
    (blind / "id2.md").write_text(head + "_No summary: the automatic summary did not pass the checks after 3 attempts._\n",
                                  encoding="utf-8")
    out = tmp_path / "judge-scores.csv"
    assert run.main(["--blind", str(blind), "--out", str(out), "--keys", str(tmp_path)], model=Mock()) == 0
    rows = {r["blind_id"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert list(rows["id1"])[:len(JUDGE_COLS)] == JUDGE_COLS
    assert (rows["id1"]["article"], rows["id1"]["level2_pass"], rows["id1"]["unsupported_deadline_or_body"]) == ("sok", "0", "2")
    assert rows["id2"]["notes"] == "withheld"


def test_per_model_table_shows_no_quote_flags_separately(tmp_path, capsys):
    hand = write(tmp_path / "hand.csv", HAND_COLS, [("a", "x", "1", "0", "0", "")])
    judge = write(tmp_path / "judge.csv", JUDGE_COLS, [
        ("a", "x", "0", "0", "1", "0", ""),   # flagged only by a quote-check failure
        ("b", "x", "0", "1", "1", "0", ""),   # a real contradiction (body) plus a no-quote claim
        ("c", "x", "1", "0", "0", "0", ""),
        ("d", "x", "0", "0", "1", "0", "")])  # other model: a not_in_source claim
    details = tmp_path / "details.jsonl"
    claim = lambda final, field="what": {"final": final, "field": field}
    details.write_text("\n".join(json.dumps(d) for d in [
        {"id": "a", "claims": [claim("supported"), claim("unsupported_no_quote")]},
        {"id": "b", "claims": [claim("contradicted", "responsible"), claim("unsupported_no_quote")]},
        {"id": "c", "claims": [claim("supported")]},
        {"id": "d", "claims": [claim("not_in_source")]}]) + "\n")
    key = tmp_path / "key.json"
    key.write_text(json.dumps({i: {"run": f"{m}-1", "arm": m, "model": f"m-{m}", "article": "x"}
                               for i, m in [("a", "small"), ("b", "small"), ("c", "small"), ("d", "large")]}))
    assert compare.main(["--hand", str(hand), "--judge", str(judge), "--key", str(key),
                         "--details", str(details)]) == 0
    out = capsys.readouterr().out
    # small: 3 summaries, 2 flagged, 1 flagged only by the quote check, 1 left without no-quote flags
    assert "| `m-small` | 3 | 2 | 1 | 1 | 1 | 1 |" in out
    assert "| `m-large` | 1 | 1 | 0 | 1 | 0 | 0 |" in out
