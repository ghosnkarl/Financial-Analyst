"""
Workflow nodes for the Financial Summary Agent.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..common import (
    add_ai_message,
    get_llm,
    increment_retry_count,
    parse_llm_json_response,
)

if TYPE_CHECKING:
    from .models import FinancialSummaryState
else:
    FinancialSummaryState = dict


def analyze_query(state: FinancialSummaryState) -> FinancialSummaryState:
    """
    Analyze the user's query to understand what type of financial summary they want.
    """
    print("  → Analyzing query...")

    llm = get_llm()

    system_prompt = """You are a financial analysis expert. Analyze the user's query to understand what they want.

Determine:
1. Query type: summary, list, analysis, trend, comparison, or report
2. Time period: specific dates, months, years, or all-time
3. Categories: specific categories or all
4. Focus areas: income, expenses, savings, specific transactions

Respond in JSON:
{
    "query_type": "summary|list|analysis|trend|comparison|report",
    "time_period": {
        "type": "specific|month|year|all",
        "value": "2025|November 2025|2025-01-01 to 2025-12-31|all"
    },
    "categories": ["all"] or ["specific", "categories"],
    "focus": "income|expenses|both|savings|specific_category",
    "output_requirements": {
        "include_charts": true/false,
        "include_tables": true/false,
        "include_totals": true/false,
        "include_breakdown": true/false
    }
}"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["user_query"]),
    ]

    response = llm.invoke(messages)

    # Track tokens
    tokens_used = response.response_metadata.get("token_usage", {})
    total_tokens = tokens_used.get("total_tokens", 0)
    print(f"     ({total_tokens} tokens)")

    try:
        spec = parse_llm_json_response(response.content)

        state["query_type"] = spec.get("query_type", "summary")
        state["metadata"] = {
            "time_period": spec.get("time_period", {}),
            "categories": spec.get("categories", ["all"]),
            "focus": spec.get("focus", "both"),
            "output_requirements": spec.get("output_requirements", {}),
            "timestamp": datetime.now().isoformat(),
        }
        add_ai_message(
            state,
            f"📊 Analyzing: {spec['query_type']} for {spec.get('focus', 'all areas')}",
        )

    except Exception as e:
        state["error"] = str(e)
        state["query_type"] = "summary"

    return state


def _parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Parse and normalize date columns in the DataFrame."""
    if "date" not in df.columns:
        return df

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if hasattr(df["date"].dtype, "tz") and df["date"].dtype.tz is not None:
        df["date"] = df["date"].dt.tz_localize(None)
    df["month"] = df["date"].dt.to_period("M")
    df["year"] = df["date"].dt.year
    return df


def _filter_by_time_period(df: pd.DataFrame, time_period: dict) -> pd.DataFrame:
    """Filter DataFrame by the specified time period."""
    if time_period.get("type") != "year" or "year" not in df.columns:
        return df

    year_value = time_period.get("value")
    if year_value and year_value != "all":
        return df[df["year"] == int(year_value)]
    return df


def _filter_by_categories(df: pd.DataFrame, categories: list) -> pd.DataFrame:
    """Filter DataFrame by the specified categories."""
    if "all" not in categories and "category" in df.columns:
        return df[df["category"].isin(categories)]
    return df


def _calculate_analysis(df: pd.DataFrame) -> dict:
    """Calculate financial analysis from the DataFrame."""
    analysis = {}

    if "amount" not in df.columns:
        return analysis

    analysis["total_transactions"] = len(df)
    analysis["total_amount"] = float(df["amount"].sum())

    if "category" in df.columns:
        income_df = df[df["amount"] > 0]
        expense_df = df[df["amount"] < 0]

        analysis["total_income"] = float(income_df["amount"].sum())
        analysis["total_expenses"] = float(expense_df["amount"].sum())
        analysis["net_savings"] = analysis["total_income"] + analysis["total_expenses"]

        analysis["by_category"] = (
            df.groupby("category")["amount"]
            .agg(["sum", "count", "mean"])
            .round(2)
            .to_dict("index")
        )

        if "month" in df.columns:
            monthly = df.groupby("month")["amount"].sum().round(2)
            analysis["by_month"] = {str(k): float(v) for k, v in monthly.items()}

    return analysis


def process_data(state: FinancialSummaryState) -> FinancialSummaryState:
    """
    Process and analyze the financial data based on the query requirements.
    """
    print("  → Processing financial data...")

    try:
        df = pd.DataFrame(state["data_full"])
        df = _parse_dates(df)

        time_period = state["metadata"].get("time_period", {})
        df = _filter_by_time_period(df, time_period)

        categories = state["metadata"].get("categories", ["all"])
        df = _filter_by_categories(df, categories)

        analysis = _calculate_analysis(df)

        state["analysis_result"] = analysis
        state["messages"].append(
            AIMessage(
                content=f"✅ Analyzed {analysis.get('total_transactions', 0)} transactions"
            )
        )

    except Exception as e:
        state["error"] = f"Error processing data: {str(e)}"
        state["analysis_result"] = {}

    return state


def generate_markdown(state: FinancialSummaryState) -> FinancialSummaryState:
    """
    Generate a well-formatted markdown document from the analysis results.
    """
    print("  → Generating markdown document...")

    llm = get_llm()

    system_prompt = """You are a financial reporting expert. Generate a professional, well-formatted markdown document.

Requirements:
- Use clear heading hierarchy (# ## ###)
- Include executive summary at the top
- Format numbers with proper currency symbols and decimals
- Use tables for structured data
- Include bullet points for lists
- Add emojis for visual appeal (💰 📊 📈 📉 ✅ ⚠️)
- Highlight key insights and trends
- End with actionable recommendations if applicable

The document should be professional yet easy to read.
Generate ONLY the markdown content, no code blocks or explanations."""

    user_prompt = f"""
User Query: {state['user_query']}

Query Type: {state['query_type']}

Analysis Results:
{json.dumps(state['analysis_result'], indent=2)}

Metadata:
{json.dumps(state['metadata'], indent=2)}

Generate a comprehensive financial report in markdown format that addresses the user's query."""

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

    response = llm.invoke(messages)

    # Track tokens
    tokens_used = response.response_metadata.get("token_usage", {})
    total_tokens = tokens_used.get("total_tokens", 0)
    print(f"     ({total_tokens} tokens)")

    # Parse markdown - it may be wrapped in code blocks
    markdown_content = response.content.strip()

    # Remove markdown code fences if present
    if markdown_content.startswith("```markdown"):
        markdown_content = markdown_content[11:].strip()
    elif markdown_content.startswith("```"):
        markdown_content = markdown_content[3:].strip()

    if markdown_content.endswith("```"):
        markdown_content = markdown_content[:-3].strip()

    # Remove leading "markdown" if it slipped through
    if markdown_content.startswith("markdown\n"):
        markdown_content = markdown_content[9:]

    state["markdown_content"] = markdown_content
    add_ai_message(state, "📝 Markdown document generated")

    return state


def save_markdown(state: FinancialSummaryState) -> FinancialSummaryState:
    """
    Save the markdown document to a file.
    """
    print("  → Saving markdown file...")

    try:
        # Create output directory if needed
        output_dir = Path(os.getenv("OUTPUT_DIR", "outputs"))
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename based on query type and timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{state['query_type']}_{timestamp}.md"
        output_path = output_dir / filename

        # Save markdown content
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(state["markdown_content"])

        state["output_path"] = str(output_path)
        add_ai_message(state, f"✅ Document saved to {output_path}")
        state["error"] = ""

    except Exception as e:
        state["error"] = f"Error saving markdown: {str(e)}"
        increment_retry_count(state)

    return state


def retry_generation(state: FinancialSummaryState) -> FinancialSummaryState:
    """
    Retry markdown generation with error context.
    """
    print(f"  → Retrying (attempt {state['retry_count']})...")

    llm = get_llm()

    system_prompt = """You are a financial reporting expert. The previous markdown generation failed.
Fix the issues and generate a corrected markdown document.

Ensure:
- Valid markdown syntax
- Proper formatting
- No special characters that might cause encoding issues
- Clear structure with headings

Generate ONLY the markdown content."""

    user_prompt = f"""
User Query: {state['user_query']}

Previous Error: {state['error']}

Analysis Results:
{json.dumps(state['analysis_result'], indent=2)}

Generate a corrected financial report in markdown format."""

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

    response = llm.invoke(messages)

    # Track tokens
    tokens_used = response.response_metadata.get("token_usage", {})
    total_tokens = tokens_used.get("total_tokens", 0)
    print(f"     ({total_tokens} tokens)")

    # Parse markdown - it may be wrapped in code blocks
    markdown_content = response.content.strip()
    if markdown_content.startswith("```"):
        lines = markdown_content.split("\n")
        markdown_content = (
            "\n".join(lines[1:-1]) if len(lines) > 2 else markdown_content
        )

    state["markdown_content"] = markdown_content
    add_ai_message(state, f"🔧 Regenerated markdown (attempt {state['retry_count']})")

    return state
