import json
import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

JSON_NOT_TABULAR = "• Not available for this JSON: pass a list of objects, a list of values, or CSV\n"

class DataAnalyzerInput(BaseModel):
    """Input schema for DataAnalyzerTool."""
    data: str = Field(..., description="Data to analyze (JSON, CSV format, or structured text)")
    analysis_type: str = Field(
        default="summary",
        description="Type of analysis: 'summary', 'trends', 'patterns', 'statistics', or 'insights'"
    )
    focus_area: Optional[str] = Field(
        default=None,
        description="Specific area to focus the analysis on"
    )

class DataAnalyzerTool(BaseTool):
    name: str = "Advanced Data Analyzer"
    description: str = (
        "Analyzes structured and unstructured data to extract insights, identify patterns, "
        "and generate statistical summaries. Supports multiple analysis types including "
        "trend analysis, pattern recognition, and comprehensive data insights."
    )
    args_schema: Type[BaseModel] = DataAnalyzerInput

    def _run(self, data: str, analysis_type: str = "summary", focus_area: Optional[str] = None) -> str:
        try:
            logger.info(f"Starting {analysis_type} analysis on data")

            parsed_data = self._parse_data(data)

            if analysis_type == "summary":
                result = self._generate_summary(parsed_data, focus_area)
            elif analysis_type == "trends":
                result = self._analyze_trends(parsed_data, focus_area)
            elif analysis_type == "patterns":
                result = self._identify_patterns(parsed_data, focus_area)
            elif analysis_type == "statistics":
                result = self._calculate_statistics(parsed_data, focus_area)
            elif analysis_type == "insights":
                result = self._extract_insights(parsed_data, focus_area)
            else:
                result = self._generate_summary(parsed_data, focus_area)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            return f"""
📊 Data Analysis Report
Generated: {timestamp}
Analysis Type: {analysis_type.title()}
Focus Area: {focus_area or 'General'}

{result}

---
💡 Tip: Try different analysis types (summary, trends, patterns, statistics, insights) for deeper understanding.
"""

        except Exception as e:
            error_msg = f"Error analyzing data: {str(e)}"
            logger.error(error_msg)
            return error_msg

    def _parse_data(self, data: str) -> Dict[str, Any]:
        try:
            return {"type": "json", "content": json.loads(data)}
        except json.JSONDecodeError:
            lines = data.strip().split('\n')
            if len(lines) > 1 and (',' in lines[0] or '\t' in lines[0]):
                separator = ',' if ',' in lines[0] else '\t'
                headers = [h.strip() for h in lines[0].split(separator)]
                rows = []
                for line in lines[1:]:
                    if line.strip():
                        rows.append([cell.strip() for cell in line.split(separator)])
                return {"type": "table", "headers": headers, "rows": rows}
            else:
                return {"type": "text", "content": data}

    def _tabulate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Turn a JSON list of objects or plain values into a table; return anything else unchanged."""
        content = data.get("content")
        if data["type"] != "json" or not isinstance(content, list) or not content:
            return data
        if all(isinstance(item, dict) for item in content):
            records = content
        elif not any(isinstance(item, (dict, list)) for item in content):
            records = [{"value": item} for item in content]
        else:
            return data
        headers = list(dict.fromkeys(key for record in records for key in record))
        rows = [
            ["" if record.get(header) is None else str(record[header]) for header in headers]
            for record in records
        ]
        return {"type": "table", "headers": headers, "rows": rows}

    def _numeric_values(self, rows: List[List[str]], col_idx: int) -> List[float]:
        values = []
        for row in rows:
            if col_idx < len(row):
                try:
                    values.append(float(row[col_idx]))
                except ValueError:
                    pass
        return values

    def _sentences(self, text: str) -> List[str]:
        return [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]

    def _generate_summary(self, data: Dict[str, Any], focus_area: Optional[str]) -> str:
        if data["type"] == "json":
            content = data["content"]
            summary = f"📋 Data Summary:\n"
            if isinstance(content, (dict, list)):
                summary += f"• Data Type: JSON with {len(content)} top-level items\n"
            else:
                summary += f"• Data Type: single JSON value ({json.dumps(content)})\n"

            if isinstance(content, dict):
                summary += f"• Keys: {', '.join(list(content.keys())[:5])}\n"
                if len(content) > 5:
                    summary += f"• ... and {len(content) - 5} more keys\n"
            elif isinstance(content, list):
                summary += f"• List with {len(content)} items\n"
                if content and isinstance(content[0], dict):
                    summary += f"• Sample keys: {', '.join(list(content[0].keys())[:3])}\n"

        elif data["type"] == "table":
            headers = data["headers"]
            rows = data["rows"]
            summary = f"📊 Table Summary:\n"
            summary += f"• Columns: {len(headers)} ({', '.join(headers[:3])}{'...' if len(headers) > 3 else ''})\n"
            summary += f"• Rows: {len(rows)}\n"
            summary += f"• Total Data Points: {len(headers) * len(rows)}\n"

        else:
            content = data["content"]
            word_count = len(content.split())
            line_count = len(content.split('\n'))
            summary = f"📝 Text Summary:\n"
            summary += f"• Word Count: {word_count}\n"
            summary += f"• Line Count: {line_count}\n"
            summary += f"• Character Count: {len(content)}\n"

        if focus_area:
            summary += f"\n🎯 Focus Area Analysis: {focus_area}\n"
            summary += self._analyze_focus_area(data, focus_area)

        return summary

    def _analyze_trends(self, data: Dict[str, Any], focus_area: Optional[str]) -> str:
        data = self._tabulate(data)
        trends = "📈 Trend Analysis:\n\n"

        if data["type"] == "table":
            headers = data["headers"]
            rows = data["rows"]

            sample = rows[:10]
            numeric_cols = [
                (i, header)
                for i, header in enumerate(headers)
                if len(self._numeric_values(sample, i)) > len(sample) * 0.5  # More than 50% numeric
            ]

            if numeric_cols:
                trends += f"• Found {len(numeric_cols)} numeric columns for trend analysis\n"
                for col_idx, col_name in numeric_cols[:3]:
                    values = self._numeric_values(rows, col_idx)
                    if len(values) > 1:
                        if values[-1] > values[0]:
                            trend_direction = "📈 Increasing"
                        elif values[-1] < values[0]:
                            trend_direction = "📉 Decreasing"
                        else:
                            trend_direction = "➡️ Stable"

                        trends += f"• {col_name}: {trend_direction} (from {values[0]:.2f} to {values[-1]:.2f})\n"
            else:
                trends += "• No clear numeric trends detected in the data\n"

        elif data["type"] == "text":
            # Analyze text trends (word frequency, sentiment indicators)
            content = data["content"].lower()
            words = re.findall(r'\b\w+\b', content)
            word_freq = {}
            for word in words:
                if len(word) > 3:  # Focus on meaningful words
                    word_freq[word] = word_freq.get(word, 0) + 1

            top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]
            trends += "• Top trending words:\n"
            for word, count in top_words:
                trends += f"  - {word}: {count} occurrences\n"

        else:
            trends += JSON_NOT_TABULAR

        return trends

    def _identify_patterns(self, data: Dict[str, Any], focus_area: Optional[str]) -> str:
        data = self._tabulate(data)
        patterns = "🔍 Pattern Analysis:\n\n"

        if data["type"] == "table":
            headers = data["headers"]
            rows = data["rows"]

            for col_idx, header in enumerate(headers):
                values = []
                for row in rows:
                    if col_idx < len(row) and row[col_idx]:
                        values.append(row[col_idx])

                if values:
                    unique_values = list(set(values))
                    if len(unique_values) < len(values) * 0.8:  # Some repetition
                        value_counts = {}
                        for val in values:
                            value_counts[val] = value_counts.get(val, 0) + 1

                        most_common = max(value_counts.items(), key=lambda x: x[1])
                        patterns += f"• {header}: Most common value is '{most_common[0]}' ({most_common[1]} times)\n"

        elif data["type"] == "text":
            content = data["content"]

            sentences = self._sentences(content)
            if len(sentences) > 1:
                patterns += f"• Text structure: {len(sentences)} sentences detected\n"

            if re.search(r'\d{4}-\d{2}-\d{2}', content):
                patterns += "• Contains date patterns (YYYY-MM-DD format)\n"
            if re.search(r'\b\d+%', content):
                patterns += "• Contains percentage values\n"
            if re.search(r'\$\d+', content):
                patterns += "• Contains currency values\n"

        else:
            patterns += JSON_NOT_TABULAR

        return patterns

    def _calculate_statistics(self, data: Dict[str, Any], focus_area: Optional[str]) -> str:
        data = self._tabulate(data)
        stats = "📊 Statistical Analysis:\n\n"

        if data["type"] == "table":
            headers = data["headers"]
            rows = data["rows"]

            for col_idx, header in enumerate(headers):
                values = self._numeric_values(rows, col_idx)
                if len(values) > 0:
                    avg = sum(values) / len(values)
                    min_val = min(values)
                    max_val = max(values)

                    stats += f"• {header}:\n"
                    stats += f"  - Average: {avg:.2f}\n"
                    stats += f"  - Range: {min_val:.2f} to {max_val:.2f}\n"
                    stats += f"  - Count: {len(values)} values\n\n"

        elif data["type"] == "text":
            content = data["content"]
            words = content.split()
            sentences = self._sentences(content)

            stats += f"• Text Statistics:\n"
            stats += f"  - Words: {len(words)}\n"
            stats += f"  - Sentences: {len(sentences)}\n"
            stats += f"  - Avg words per sentence: {len(words) / max(len(sentences), 1):.1f}\n"
            stats += f"  - Characters: {len(content)}\n"

        else:
            stats += JSON_NOT_TABULAR

        return stats

    def _extract_insights(self, data: Dict[str, Any], focus_area: Optional[str]) -> str:
        return "💡 Key Insights:\n\n" + "\n".join([
            self._generate_summary(data, focus_area),
            self._analyze_trends(data, focus_area),
            self._identify_patterns(data, focus_area),
        ])

    def _analyze_focus_area(self, data: Dict[str, Any], focus_area: str) -> str:
        focus_analysis = ""
        focus_lower = focus_area.lower()

        if data["type"] == "text":
            content = data["content"].lower()
            if focus_lower in content:
                mentions = content.count(focus_lower)
                focus_analysis += f"• '{focus_area}' mentioned {mentions} times in the text\n"

                sentences = self._sentences(data["content"])
                relevant_sentences = [s for s in sentences if focus_lower in s.lower()][:3]
                if relevant_sentences:
                    focus_analysis += "• Relevant context:\n"
                    for sentence in relevant_sentences:
                        focus_analysis += f"  - {sentence[:100]}...\n"

        elif data["type"] == "table":
            headers = data["headers"]
            relevant_cols = [h for h in headers if focus_lower in h.lower()]
            if relevant_cols:
                focus_analysis += f"• Found relevant columns: {', '.join(relevant_cols)}\n"

        return focus_analysis
