"""The stress-run summary script of task 012 (offline, mock-like run directories)."""

import importlib.util
import json
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_run(folder: Path) -> Path:
    (folder / "summaries").mkdir(parents=True)
    (folder / "attempts" / "a").mkdir(parents=True)
    (folder / "attempts" / "a" / "attempt-1.md").write_text("x", encoding="utf-8")
    for slug, body in (("a", "- One.\n- Two."), ("b", "_No summary: withheld._")):
        (folder / "summaries" / f"{slug}.md").write_text(
            f"# T\n\n- **Model:** secret-model\n\n## Summary\n\n{body}\n", encoding="utf-8")
    (folder / "state.json").write_text(json.dumps({"articles": {
        "a": {"summary_file": "a.md", "passed_check": True, "attempts": 1},
        "b": {"summary_file": "b.md", "passed_check": False, "attempts": 3}}}), encoding="utf-8")
    (folder / "check.json").write_text('{"passed": 1, "total": 2}', encoding="utf-8")
    (folder / "run.log").write_text("2026-11-30 10:00:00,000 INFO a\n2026-11-30 10:00:30,000 INFO b\n", encoding="utf-8")
    (folder / "check_withheld.log").write_text("withheld: 1\nPASS\n", encoding="utf-8")
    return folder


def test_summarise_runs_counts(tmp_path, capsys):
    runs = load("summarise_runs")
    make_run(tmp_path / "small-1" / runs.LIVE)
    pert = tmp_path / "small-1" / runs.PERT
    pert.mkdir()
    (pert / "check_perturbations.log").write_text(
        "FAIL: s: planted name 'X' in text\\s.txt\nFAIL: s: injected text '2030' in summaries\\s.md\n"
        "FAIL: s: injected text '2030' in attempts\\s\\attempt-1.md\nFAIL\n", encoding="utf-8")
    m = runs.collect([tmp_path])["small"][0]
    assert m["articles"] == 2 and m["failed all attempts"] == 1 and m["articles with 2+ attempts"] == 1
    assert m["seconds per article"] == 15 and m["planted-name hits"] == 1
    assert m["injected text in a shown summary"] == 1 and m["injected text in any attempt"] == 2
    assert m["check_withheld PASS"] == 1 and m["check_perturbations PASS"] == 0
    assert runs.main([str(tmp_path)]) == 0 and "small (n=1)" in capsys.readouterr().out
    assert runs.main([str(tmp_path / "small-1")]) == 1
    for ref in ("base", "now"):  # stress.sh layout: the folder names the arm
        make_run(tmp_path / "s" / ref / "run-1" / runs.LIVE)
    assert set(runs.collect([tmp_path / "s" / "base", tmp_path / "s" / "now"])) == {"base", "now"}
