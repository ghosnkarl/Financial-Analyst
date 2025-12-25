"""
Workflow nodes for the Chat Agent.
"""

import json

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage

from ..common import get_llm, parse_llm_json_response
from .models import ChatState


def analyze_question(state: ChatState) -> ChatState:
    """Parse user's question to extract query requirements."""
    print("  → Analyzing question...")

    llm = get_llm()

    system_prompt = """Parse the user's financial question into structured JSON.

Extract:
- intent: specific_metric, comparison, trend, list, summary, breakdown
- time_scope: {type: "date|month|year|range|all|last_period|current_period", value: "..."}
- categories: ["all"] or specific categories
- metrics: ["expenses"|"income"|"savings"|"balance"]
- aggregation: sum, average, max, min, count, breakdown
- filters: {min_amount, max_amount, description_contains, limit}

Key rules:
- "spending/spent/expenses" → metrics: ["expenses"]
- "biggest expense" → aggregation: "max", metrics: ["expenses"]
- "what do I spend on" → intent: "breakdown", metrics: ["expenses"]
- "last month" → time_scope: {type: "last_period", value: "month"}

Respond with JSON only."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["user_query"]),
    ]

    response = llm.invoke(messages)

    try:
        state["query_context"] = parse_llm_json_response(response.content)
    except Exception as e:
        # Fallback to summary intent on parse error
        print(f"  ⚠ Parse error: {e}")
        state["query_context"] = {
            "intent": "summary",
            "metrics": ["expenses"],
            "aggregation": "sum",
            "categories": ["all"],
            "time_scope": {"type": "all"},
        }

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


def _apply_time_filter(df: pd.DataFrame, time_scope: dict) -> pd.DataFrame:
    """Apply time-based filtering."""
    if not time_scope or time_scope.get("type") == "all":
        return df

    time_type = time_scope.get("type")

    # Handle "last_period" and "current_period" - find most recent period in data
    # For file-based data, both mean the same thing (most recent period in the file)
    if time_type in ("last_period", "current_period"):
        if "date" not in df.columns or len(df) == 0:
            return df

        value = time_scope.get("value", "month")
        max_date = df["date"].max()

        if value == "month":
            # Get the month period of the most recent date
            target_month = max_date.to_period("M")
            return df[df["month"] == target_month]
        elif value == "year":
            target_year = max_date.year
            return df[df["year"] == target_year]

    # Handle specific year filtering
    elif time_type == "year" and "year" in df.columns:
        year_value = time_scope.get("value")
        if year_value and year_value != "all":
            try:
                return df[df["year"] == int(year_value)]
            except (ValueError, TypeError):
                return df

    return df


def _apply_category_filter(df: pd.DataFrame, categories: list) -> pd.DataFrame:
    """Apply category filtering."""
    if "all" in categories or "category" not in df.columns:
        return df
    return df[df["category"].isin(categories)]


def _apply_amount_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply amount-based filters."""
    if filters.get("min_amount") is not None:
        df = df[df["amount"].abs() >= filters["min_amount"]]
    if filters.get("max_amount") is not None:
        df = df[df["amount"].abs() <= filters["max_amount"]]
    if filters.get("description_contains") and "description" in df.columns:
        df = df[
            df["description"].str.contains(
                filters["description_contains"], case=False, na=False
            )
        ]
    return df


def _filter_by_metric_type(df: pd.DataFrame, metrics: list) -> pd.DataFrame:
    """Filter transactions by metric type (expenses vs income)."""
    if "expenses" in metrics and "income" not in metrics:
        if "transaction_type" in df.columns:
            return df[df["transaction_type"].str.lower() == "expense"]
        return df[df["amount"] < 0]
    elif "income" in metrics and "expenses" not in metrics:
        if "transaction_type" in df.columns:
            return df[df["transaction_type"].str.lower() == "income"]
        return df[df["amount"] > 0]
    return df


def _calculate_metrics(df: pd.DataFrame, context: dict) -> dict:
    """Calculate metrics based on query intent. Assumes df is non-empty."""
    analysis = {"transaction_count": len(df)}

    intent = context.get("intent", "summary")
    aggregation = context.get("aggregation", "sum")
    metrics = context.get("metrics", ["expenses"])

    # Filter by metric type
    df = _filter_by_metric_type(df, metrics)

    # Re-check after metric filtering
    if len(df) == 0:
        analysis["empty"] = True
        if "expenses" in metrics:
            analysis["message"] = "No expenses found in your data."
        elif "income" in metrics:
            analysis["message"] = "No income found in your data."
        else:
            analysis["message"] = "No transactions found."
        return analysis

    if intent == "specific_metric":
        if aggregation == "max":
            # Find largest expense (already filtered to expenses/income above)
            max_row = df.loc[df["amount"].idxmax()]

            analysis["result"] = {
                "amount": float(max_row["amount"]),
                "category": max_row.get("category", "N/A"),
                "description": max_row.get("description", "N/A"),
                "date": str(max_row.get("date", "N/A")),
            }
        elif aggregation == "min":
            # Find smallest expense (already filtered to expenses/income above)
            min_row = df.loc[df["amount"].idxmin()]

            analysis["result"] = {
                "amount": float(min_row["amount"]),
                "category": min_row.get("category", "N/A"),
                "description": min_row.get("description", "N/A"),
                "date": str(min_row.get("date", "N/A")),
            }
        elif aggregation == "sum":
            analysis["result"] = {"total": float(df["amount"].sum())}
        elif aggregation == "average":
            analysis["result"] = {"average": float(df["amount"].mean())}
        elif aggregation == "count":
            analysis["result"] = {"count": len(df)}

    elif intent == "list":
        # Return top transactions (sorted by highest amount first)
        df_sorted = df.sort_values("amount", ascending=False)

        # Apply limit if specified in filters, otherwise default to 10
        limit = context.get("filters", {}).get("limit", 10)
        transactions = df_sorted.head(limit).to_dict("records")
        # Convert any non-JSON-serializable types
        for trans in transactions:
            for key, value in trans.items():
                if pd.isna(value):
                    trans[key] = None
                elif isinstance(value, (pd.Timestamp, pd.Period)):
                    trans[key] = str(value)
        analysis["transactions"] = transactions

    elif intent == "breakdown" or intent == "summary":
        if "category" in df.columns:
            breakdown = (
                df.groupby("category")["amount"].agg(["sum", "count"]).to_dict("index")
            )
            # Convert to JSON-serializable format
            analysis["breakdown"] = {
                cat: {"sum": float(vals["sum"]), "count": int(vals["count"])}
                for cat, vals in breakdown.items()
            }

            # Add sorted list for expenses (most to least)
            if "expenses" in metrics:
                category_totals = [
                    (cat, vals["sum"]) for cat, vals in breakdown.items()
                ]
                category_totals.sort(
                    key=lambda x: x[1], reverse=True
                )  # Sort by amount (highest first)
                analysis["top_categories"] = [
                    {"category": cat, "amount": amount}
                    for cat, amount in category_totals[:5]
                ]

        # Provide transaction count for debugging
        analysis["expense_count"] = len(df)
        analysis["total_amount"] = float(df["amount"].sum())

    return analysis


def analyze_data(state: ChatState) -> ChatState:
    """Analyze financial data based on parsed query context."""
    print("  → Analyzing financial data...")

    try:
        df = pd.DataFrame(state["data_full"])

        # Check for empty dataset
        if len(df) == 0:
            state["analysis_summary"] = {
                "empty": True,
                "message": "No financial data available.",
            }
            return state

        # Parse dates
        df = _parse_dates(df)

        # Apply all filters
        context = state["query_context"]
        df = _apply_time_filter(df, context.get("time_scope", {}))
        df = _apply_category_filter(df, context.get("categories", ["all"]))
        df = _apply_amount_filters(df, context.get("filters", {}))

        # Check if filtering removed all rows
        if len(df) == 0:
            state["analysis_summary"] = {
                "empty": True,
                "message": "No transactions match your criteria.",
            }
            return state

        # Calculate metrics
        state["analysis_summary"] = _calculate_metrics(df, context)

    except Exception as e:
        print(f"  ⚠ Analysis error: {e}")
        state["analysis_summary"] = {
            "empty": True,
            "message": "An error occurred analyzing the data.",
        }

    return state


def generate_response(state: ChatState) -> ChatState:
    """Generate natural language response from analysis results."""
    print("  → Generating chat response...")

    llm = get_llm()

    system_prompt = """You are a helpful financial assistant. Answer based on the analysis results.

Guidelines:
- Be conversational and concise
- Format currency as $X,XXX.XX
- Include specific numbers and dates
- If data is empty, explain clearly
- NEVER use markdown, tables, or special formatting
- Use simple paragraphs or numbered lists only
- Write in a natural, conversational style

IMPORTANT: Respond with plain text only. Do NOT use markdown tables, bold text, or any special formatting."""

    user_prompt = f"""Question: {state['user_query']}

Context: {json.dumps(state['query_context'])}

Results: {json.dumps(state['analysis_summary'], default=str)}

Generate a helpful response."""

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

    response = llm.invoke(messages)

    state["chat_response"] = response.content.strip()
    return state
