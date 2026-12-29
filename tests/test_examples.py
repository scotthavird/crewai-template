"""Business example: running every analysis must keep every report."""
from __future__ import annotations

import importlib
from pathlib import Path


def test_run_all_keeps_each_report(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "examples"))
    example = importlib.import_module("business_analysis_example")
    monkeypatch.chdir(tmp_path)

    def fake_run(text):
        def run():
            Path("report.md").write_text(text)
            return text

        return run

    monkeypatch.setattr(example, "run_business_analysis", fake_run("one"))
    monkeypatch.setattr(example, "run_competitive_analysis", fake_run("two"))
    monkeypatch.setattr(example, "run_product_research", fake_run("three"))

    example.run_all()

    assert {p.name: p.read_text() for p in tmp_path.iterdir()} == {
        "report_market.md": "one",
        "report_competitive.md": "two",
        "report_product.md": "three",
    }
