"""
Unified Financial Agent - Single LangGraph with Intelligent Routing

This agent uses a unified LangGraph architecture to:
- Classify user intent (chart, markdown, or both)
- Route to appropriate generation nodes
- Execute chart and markdown generation in parallel when needed
- Maintain shared state across the entire workflow
"""

import json
import os
from typing import Annotated, Literal, TypedDict

import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env file BEFORE importing agents
# This ensures the config module gets the correct environment variables
load_dotenv()

from agents.chart.agent import ChartAgent
from agents.chat.agent import ChatAgent
from agents.summary.agent import FinancialSummaryAgent
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

# ============================================================================
# API Configuration
# ============================================================================

API_KEY = os.getenv("API_KEY", "")
LLM_MODEL = os.getenv("CHAT_MODEL", "")
MODEL_URL = os.getenv("LLM_URL", "")


# ============================================================================
# Unified State Definition
# ============================================================================


class UnifiedFinancialState(TypedDict):
    """Unified state for the entire financial agent workflow"""

    messages: Annotated[list, "The conversation history"]
    user_query: str
    financial_data: dict
    # Classification results
    output_type: str  # "chart" | "markdown" | "chat" | "both"
    classification: dict
    # Output requests
    chart_request: str
    markdown_request: str
    chat_request: str
    # Results from sub-agents
    chart_result: dict
    markdown_result: dict
    chat_result: dict
    # Final output
    status: str
    error: str


# ============================================================================
# Agent Nodes
# ============================================================================


def classify_request_node(state: UnifiedFinancialState) -> UnifiedFinancialState:
    """
    Classify the user's request to determine what type of output they want.
    This is now a proper graph node with state management.
    """
    print("\n🔍 Classifying request...")

    llm = ChatOpenAI(
        model=LLM_MODEL,
        base_url=MODEL_URL,
        api_key=API_KEY,
    )

    system_prompt = """You are an AI assistant that classifies user requests for financial analysis.

Determine what type of output the user wants:
- "chart": User wants a visual chart/graph/plot (e.g., "show me a bar chart", "visualize my expenses")
- "markdown": User wants a formal text report/summary/document (e.g., "generate a summary report", "create a monthly breakdown")
- "chat": User wants a quick conversational answer to a question (e.g., "What was my biggest expense?", "How much did I spend on groceries?")
- "both": User wants both visualization and report (e.g., "analyze my finances with charts and summary")

Respond in JSON:
{
    "output_type": "chart|markdown|chat|both",
    "primary_intent": "brief description of what user wants",
    "chart_request": "specific chart request if applicable (null if not)",
    "markdown_request": "specific markdown/report request if applicable (null if not)",
    "chat_request": "specific question if applicable (null if not)"
}

Examples:
- "Generate a summary of my finances" -> output_type: "markdown"
- "Show me a bar chart of expenses" -> output_type: "chart"
- "What was my biggest expense?" -> output_type: "chat"
- "How much did I spend on groceries in 2025?" -> output_type: "chat"
- "Give me a list of my expenses in 2025" -> output_type: "markdown"
- "Analyze my income vs expenses with a chart and detailed report" -> output_type: "both"
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["user_query"]),
    ]

    response = llm.invoke(messages)

    # Track tokens
    tokens_used = response.response_metadata.get("token_usage", {})
    total_tokens = tokens_used.get("total_tokens", 0)

    try:
        # Clean up response
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        classification = json.loads(content)

        state["output_type"] = classification.get("output_type", "markdown")
        state["classification"] = classification
        state["chart_request"] = (
            classification.get("chart_request") or f"Visualize: {state['user_query']}"
        )
        state["markdown_request"] = (
            classification.get("markdown_request") or state["user_query"]
        )
        state["chat_request"] = (
            classification.get("chat_request") or state["user_query"]
        )

        state["messages"].append(
            AIMessage(
                content=f"🎯 Classified as: {classification['output_type']} - {classification.get('primary_intent', '')}"
            )
        )

        print(
            f"✓ Classified as: {classification['output_type'].upper()} ({total_tokens} tokens)"
        )

    except Exception as e:
        # Default to markdown if classification fails
        state["output_type"] = "markdown"
        state["classification"] = {
            "output_type": "markdown",
            "primary_intent": state["user_query"],
        }
        state["markdown_request"] = state["user_query"]
        state["error"] = f"Classification error (defaulting to markdown): {str(e)}"
        print("⚠ Classification failed, defaulting to markdown")

    return state


def generate_chart_node(state: UnifiedFinancialState) -> UnifiedFinancialState:
    """
    Generate chart using the ChartAgent.
    """
    print("\n📊 Generating chart...")

    agent = ChartAgent()

    state["messages"].append(AIMessage(content="📊 Generating chart..."))

    try:
        chart_result = agent.generate_chart(
            state["chart_request"], chart_data=state["financial_data"]
        )
        # Convert ChartState to dict format for storage
        state["chart_result"] = {
            "status": (
                "success"
                if chart_result.get("image_path") and not chart_result.get("error")
                else "failed"
            ),
            "image_path": chart_result.get("image_path", ""),
            "error": chart_result.get("error", ""),
            "chart_type": chart_result.get("chart_type", ""),
        }

        if state["chart_result"]["status"] == "success":
            state["messages"].append(
                AIMessage(
                    content=f"✅ Chart created: {state['chart_result']['image_path']}"
                )
            )
            print(f"✓ Chart saved: {state['chart_result']['image_path']}")
        else:
            state["messages"].append(
                AIMessage(
                    content=f"⚠️ Chart generation failed: {state['chart_result'].get('error', 'Unknown error')}"
                )
            )
            print(
                f"✗ Chart failed: {state['chart_result'].get('error', 'Unknown error')}"
            )

    except Exception as e:
        state["chart_result"] = {"status": "failed", "error": str(e)}
        state["error"] = f"Chart generation error: {str(e)}"
        state["messages"].append(AIMessage(content=f"❌ Chart error: {str(e)}"))
        print(f"✗ Chart error: {str(e)}")

    return state


def generate_markdown_node(state: UnifiedFinancialState) -> UnifiedFinancialState:
    """
    Generate markdown report using the FinancialSummaryAgent.
    """
    print("\n📝 Generating markdown report...")

    agent = FinancialSummaryAgent()

    state["messages"].append(AIMessage(content="📝 Generating markdown report..."))

    try:
        markdown_result = agent.generate(
            state["markdown_request"], state["financial_data"]
        )
        state["markdown_result"] = markdown_result

        if markdown_result["status"] == "success":
            state["messages"].append(
                AIMessage(
                    content=f"✅ Report created: {markdown_result['output_path']}"
                )
            )
            print(f"✓ Report saved: {markdown_result['output_path']}")
        else:
            state["messages"].append(
                AIMessage(
                    content=f"⚠️ Report generation failed: {markdown_result.get('error', 'Unknown error')}"
                )
            )
            print(f"✗ Report failed: {markdown_result.get('error', 'Unknown error')}")

    except Exception as e:
        state["markdown_result"] = {"status": "failed", "error": str(e)}
        state["error"] = f"Markdown generation error: {str(e)}"
        state["messages"].append(AIMessage(content=f"❌ Markdown error: {str(e)}"))
        print(f"✗ Report error: {str(e)}")

    return state


def generate_chat_node(state: UnifiedFinancialState) -> UnifiedFinancialState:
    """
    Generate chat response using the ChatAgent.
    """
    print("\n💬 Generating chat response...")

    agent = ChatAgent()

    state["messages"].append(AIMessage(content="💬 Answering your question..."))

    try:
        chat_result = agent.answer_question(
            state["chat_request"], state["financial_data"]
        )

        state["chat_result"] = {
            "status": chat_result.get("status", "failed"),
            "response": chat_result.get("response", ""),
            "error": chat_result.get("error", ""),
            "query_context": chat_result.get("query_context", {}),
        }

        if state["chat_result"]["status"] == "success":
            state["messages"].append(
                AIMessage(content=f"✅ Answer: {state['chat_result']['response']}")
            )
            print("✓ Chat response generated")
        else:
            state["messages"].append(
                AIMessage(
                    content=f"⚠️ Chat failed: {state['chat_result'].get('error', 'Unknown error')}"
                )
            )
            print(
                f"✗ Chat failed: {state['chat_result'].get('error', 'Unknown error')}"
            )

    except Exception as e:
        state["chat_result"] = {"status": "failed", "error": str(e), "response": ""}
        state["error"] = f"Chat generation error: {str(e)}"
        state["messages"].append(AIMessage(content=f"❌ Chat error: {str(e)}"))
        print(f"✗ Chat error: {str(e)}")

    return state


def finalize_results_node(state: UnifiedFinancialState) -> UnifiedFinancialState:
    """
    Finalize and aggregate results from all generation nodes.
    """
    # Determine overall status
    if state["output_type"] == "chart":
        state["status"] = state.get("chart_result", {}).get("status", "failed")
    elif state["output_type"] == "markdown":
        state["status"] = state.get("markdown_result", {}).get("status", "failed")
    elif state["output_type"] == "chat":
        state["status"] = state.get("chat_result", {}).get("status", "failed")
    elif state["output_type"] == "both":
        chart_status = state.get("chart_result", {}).get("status", "failed")
        markdown_status = state.get("markdown_result", {}).get("status", "failed")

        if chart_status == "success" and markdown_status == "success":
            state["status"] = "success"
        elif chart_status == "success" or markdown_status == "success":
            state["status"] = "partial_success"
        else:
            state["status"] = "failed"

    state["messages"].append(
        AIMessage(content=f"🎉 Processing complete - Status: {state['status']}")
    )

    print(f"\n✓ Complete! Status: {state['status']}")

    return state


# ============================================================================
# Routing Functions
# ============================================================================


def route_after_classification(
    state: UnifiedFinancialState,
) -> Literal["chart", "markdown", "chat", "both_chart"]:
    """
    Route to appropriate generation nodes based on classification.
    """
    output_type = state.get("output_type", "markdown")

    if output_type == "chart":
        return "chart"
    elif output_type == "markdown":
        return "markdown"
    elif output_type == "chat":
        return "chat"
    else:  # "both"
        return "both_chart"


def route_after_chart_in_both(
    state: UnifiedFinancialState,
) -> Literal["markdown_both", "finalize"]:
    """
    After generating chart in "both" mode, route to markdown generation.
    """
    if state.get("output_type") == "both":
        return "markdown_both"
    else:
        return "finalize"


# ============================================================================
# Build Unified Graph
# ============================================================================


def create_unified_graph():
    """
    Create the unified financial agent graph.

    Graph structure:
    1. classify_request -> Routes based on output_type
    2a. generate_chart -> finalize (if chart only)
    2b. generate_markdown -> finalize (if markdown only)
    2c. generate_chat -> finalize (if chat only)
    2d. generate_chart -> generate_markdown -> finalize (if both, sequential for now)
    """
    workflow = StateGraph(UnifiedFinancialState)

    # Add nodes
    workflow.add_node("classify", classify_request_node)
    workflow.add_node("generate_chart", generate_chart_node)
    workflow.add_node("generate_markdown", generate_markdown_node)
    workflow.add_node("generate_chat", generate_chat_node)
    workflow.add_node("finalize", finalize_results_node)

    # Set entry point
    workflow.set_entry_point("classify")

    # Conditional routing after classification
    workflow.add_conditional_edges(
        "classify",
        route_after_classification,
        {
            "chart": "generate_chart",
            "markdown": "generate_markdown",
            "chat": "generate_chat",
            "both_chart": "generate_chart",
        },
    )

    # After chart generation, route based on whether we need markdown too
    workflow.add_conditional_edges(
        "generate_chart",
        route_after_chart_in_both,
        {
            "markdown_both": "generate_markdown",
            "finalize": "finalize",
        },
    )

    # For markdown-only, chat-only, or markdown-after-chart path
    workflow.add_edge("generate_markdown", "finalize")
    workflow.add_edge("generate_chat", "finalize")

    # End after finalize
    workflow.add_edge("finalize", END)

    return workflow.compile()


# ============================================================================
# Main Interface
# ============================================================================


class UnifiedFinancialAgent:
    """
    Unified agent with single LangGraph architecture.
    """

    def __init__(self):
        self.graph = create_unified_graph()

    def process(self, query: str, financial_data: dict) -> dict:
        """
        Process user query through the unified graph.

        Args:
            query: User's natural language query
            financial_data: Dictionary with financial transaction data

        Returns:
            Result dictionary with outputs and metadata
        """
        num_records = (
            len(financial_data.get(list(financial_data.keys())[0], []))
            if financial_data
            else 0
        )
        print(f"\n🚀 Starting analysis ({num_records} records)")
        print(f"Query: {query}")

        initial_state = {
            "messages": [HumanMessage(content=query)],
            "user_query": query,
            "financial_data": financial_data,
            "output_type": "",
            "classification": {},
            "chart_request": "",
            "markdown_request": "",
            "chat_request": "",
            "chart_result": {},
            "markdown_result": {},
            "chat_result": {},
            "status": "",
            "error": "",
        }

        # Execute the graph
        final_state = self.graph.invoke(initial_state)

        # Format results
        results = {
            "query": query,
            "classification": final_state["classification"],
            "outputs": {},
            "status": final_state["status"],
            "error": final_state.get("error", ""),
            "messages": [msg.content for msg in final_state["messages"]],
        }

        # Add outputs based on what was generated
        if final_state.get("chart_result"):
            results["outputs"]["chart"] = final_state["chart_result"]

        if final_state.get("markdown_result"):
            results["outputs"]["markdown"] = final_state["markdown_result"]

        if final_state.get("chat_result"):
            results["outputs"]["chat"] = final_state["chat_result"]

        return results
