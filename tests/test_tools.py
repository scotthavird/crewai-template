"""Unit tests for the custom tools — call `_run` directly with mocked I/O."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from crewai_template.tools import (
    DataAnalyzerTool,
    WebScraperTool,
)
from crewai_template.tools.custom_tool import (
    _word_count,
)


def test_word_count_basic():
    assert _word_count("the quick brown fox") == 4
    assert _word_count("") == 0


def test_web_scraper_extracts_text():
    fake_html = b"<html><body><p>Hello world</p><script>x=1</script></body></html>"
    fake_response = MagicMock(content=fake_html, raise_for_status=lambda: None)

    with (
        patch("crewai_template.tools.web_scraper.requests.get", return_value=fake_response),
        patch("crewai_template.tools.web_scraper.time.sleep"),
    ):
        result = WebScraperTool()._run(url="https://example.com", max_content_length=1000)

    assert "Hello world" in result
    assert "x=1" not in result


def test_web_scraper_handles_request_failure():
    import requests

    with (
        patch(
            "crewai_template.tools.web_scraper.requests.get",
            side_effect=requests.RequestException("boom"),
        ),
        patch("crewai_template.tools.web_scraper.time.sleep"),
    ):
        result = WebScraperTool()._run(url="https://example.com")

    assert "Failed to scrape" in result


def test_data_analyzer_summary_on_text():
    result = DataAnalyzerTool()._run(data="Hello world. This is a test.", analysis_type="summary")
    assert "Word Count" in result
    assert "Summary" in result


def test_web_scraper_null_length_means_no_limit():
    fake_response = MagicMock(content=b"<p>" + b"a" * 6000 + b"</p>", raise_for_status=lambda: None)

    with (
        patch("crewai_template.tools.web_scraper.requests.get", return_value=fake_response),
        patch("crewai_template.tools.web_scraper.time.sleep"),
    ):
        result = WebScraperTool().run(url="https://example.com", max_content_length=None)

    assert "a" * 6000 in result


SALES = [
    pytest.param("region,sales\nEU,1\nEU,5\nUS,6", id="csv"),
    pytest.param(
        '[{"region": "EU", "sales": 1}, {"region": "EU", "sales": 5}, {"region": "US", "sales": 6}]', id="json"
    ),
]


@pytest.mark.parametrize("data", SALES)
def test_data_analyzer_reads_csv_and_json_records_alike(data):
    tool = DataAnalyzerTool()
    assert "sales: 📈 Increasing (from 1.00 to 6.00)" in tool._run(data=data, analysis_type="trends")
    assert "region: Most common value is 'EU' (2 times)" in tool._run(data=data, analysis_type="patterns")
    assert "Average: 4.00" in tool._run(data=data, analysis_type="statistics")


@pytest.mark.parametrize("data", SALES)
def test_data_analyzer_insights_include_the_analysis(data):
    result = DataAnalyzerTool()._run(data=data, analysis_type="insights")
    assert "sales: 📈 Increasing (from 1.00 to 6.00)" in result
    assert "region: Most common value is 'EU' (2 times)" in result


def test_data_analyzer_json_edge_shapes():
    tool = DataAnalyzerTool()
    assert "Average: 2.00" in tool._run(data="[1, 2, 3]", analysis_type="statistics")
    # A missing or null field is skipped, not counted as a value.
    assert "Count: 1 values" in tool._run(data='[{"a": 1}, {"b": "x"}, {"a": null}]', analysis_type="statistics")
    for analysis_type in ("trends", "patterns", "statistics"):
        assert "Not available for this JSON" in tool._run(data='{"a": 1}', analysis_type=analysis_type)


@pytest.mark.parametrize("data", ["42", "true", "null"])
def test_data_analyzer_summary_on_json_scalar(data):
    assert f"single JSON value ({data})" in DataAnalyzerTool()._run(data=data)


def test_data_analyzer_counts_only_real_sentences():
    tool = DataAnalyzerTool()
    stats = tool._run(data="One two. Three four.", analysis_type="statistics")
    assert "Sentences: 2" in stats
    assert "Avg words per sentence: 2.0" in stats
    patterns = tool._run(data="Up 50% now. Three four.", analysis_type="patterns")
    assert "2 sentences detected" in patterns
    assert "percentage values" in patterns
