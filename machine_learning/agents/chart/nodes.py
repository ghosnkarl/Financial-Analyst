"""
Workflow nodes for the Chart Generation Agent.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..common import (
    add_ai_message,
    get_coder_llm,
    get_llm,
    increment_retry_count,
    parse_llm_code_response,
    parse_llm_json_response,
)

if TYPE_CHECKING:
    from .models import ChartState
else:
    ChartState = dict

from .metadata import create_metadata


def analyze_request(state: ChartState) -> ChartState:
    """Enhanced request analysis with better parsing and understanding."""
    print("🔁 Analyzing chart requirements...")

    llm = get_llm()

    system_prompt = """You are an expert data visualization specialist. Analyze the user's request comprehensively.

    Extract:
    1. Chart type (linear, bar, scatter, histogram, pie, box, heatmap, violin, area, etc.)
    2. Data requirements (specific numbers, ranges, distributions)
    3. Visual parameters (colors, styles, themes)
    4. Special features (annotations, grid, legend, etc.)

    Respond in JSON:
    {
        "chart_type": "specific chart type",
        "data_requirements": {
            "type": "what kind of data",
            "size": "how many points",
            "distribution": "any specific distribution",
            "categories": ["if applicable"]
        },
        "visual_styles": {
            "title": "chart title",
            "xlabel": "x-axis label",
            "ylabel": "y-axis label",
            "colors": "color scheme",
            "style": "seaborn style",
            "figsize": [width, height]
        },
        "features": {
            "grid": true/false,
            "legend": true/false,
            "annotations": "any specific annotations",
            "transparency": alpha_value
        }
    }
"""
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["chart_request"]),
    ]

    response = llm.invoke(messages)

    try:
        spec = parse_llm_json_response(response.content)

        state["chart_type"] = spec.get("chart_type", "line")
        state["chart_params"] = {
            **spec.get("visual_styles", {}),
            **spec.get("features", {}),
        }

        state["metadata"] = {
            "data_requirements": spec.get("data_requirements", {}),
            "timestamp": datetime.now().isoformat(),
        }

        add_ai_message(
            state,
            f"📊 Analyzing: {spec['chart_type']} chart with {spec.get('visual_style', {}).get('style', 'default')} style",
        )
    except Exception as e:
        state["error"] = str(e)
        state["chart_type"] = "line"

    return state


def prepare_data(state: ChartState) -> ChartState:
    """Enhanced data generation with more realistic and varied datasets."""

    state["chart_data_metadata"] = create_metadata(
        state["chart_data_full"], sample_size=5
    )

    return state


def synthesize_code(state: ChartState) -> ChartState:
    """Generate high-quality matplotlib code with professional styling."""
    print("🔁 Generating visualization code...")

    llm = get_coder_llm()

    output_dir = Path(os.getenv("OUTPUT_DIR", "outputs"))
    output_path = output_dir / f"chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    state["output_path"] = str(output_path)

    system_prompt = """You are a matplotlib visualization expert. Generate professional, publication-quality code.

    ⚠️ CRITICAL - Data Format (READ THIS FIRST):
    The 'chart_data' variable is a DICTIONARY (NOT a DataFrame):
        chart_data = {"date": [...], "amount": [...], "category": [...]}

    🚨 MANDATORY FIRST LINE OF CODE:
        df = pd.DataFrame(chart_data)
    
    Example of CORRECT usage:
        df = pd.DataFrame(chart_data) # ✅ First line
        df['date'] = pd.to_datetime(df['date'], format='mixed', errors='coerce') # ✅ Use df
        df['month'] = df['date'].dt.month # ✅ Use .dt on DataFrame column
        grouped = df.groupby('category')['amount'].sum() # ✅ Use df
    
    Example of WRONG usage (DO NOT DO THIS):
        chart_data['date'] = pd.to_datetime(chart_data['date']) # ❌ Modiying dict creates Index
        chart_data['date'].dt.month # ❌ Index objects don't have .dt accessor
    
    DO NOT use pandas methods directly on chart_data dictionary!

    🔧 DATETIME HANDLING - MANDATORY STEPS:
    If working with date columns, USE THIS EXACT CODE (copy-paste it):

        df = pd.DataFrame(chart_data)
        df['date'] = pd.to_datetime(df['date'], format='mixed', errors='coerce')
        # Remove timezone (ISO dates have UTC timezone) - CRITICAL!
        if hasattr(df['date'].dtype, 'tz') and df['date'].dtype.tz is not None:
            df['date'] = df['date'].dt.tz_localize(None)
        # Now safe to use .dt operations and comparisons
        df['month'] = df['date'].dt.to_period('M')

    DO NOT skip the timezone removal step! ISO 8601 dates (like "2025-11-18T05:16:39.819Z")
    have UTC timezone which MUST be removed BEFORE:
      - Using .dt.to_period()
      - Comparing dates (e.g., df['date'] > some_date)
      - Filtering by date ranges
      - Any datetime arithmetic

    If you need to filter by dates, ensure all dates are timezone-naive:
        start_date = pd.to_datetime('2025-01-01')  # Creates timezone-naive datetime
        filtered = df[df['date'] >= start_date]  # Works after tz_localize(None)

    Requirements:
    - Import necessary libraries (matplotlib.pyplot as plt, pandas as pd if needed, numpy as np)
    - Set appropriate figure size and DPI
    - Apply seaborn style if specified
    - Use professional color schemes
    - Add proper labels, title, and legend
    - Configure grid, spines, and ticks appropriately
    - Save with high quality (dpi=300, bbox_inches='tight')
    - Do not display the plot with plt.show()
    - Close figure after saving with plt.close()

    Generate complete, executable code. Return ONLY Python code."""

    user_prompt = f"""
    Chart Type: {state['chart_type']}
    Data Structure:
    {json.dumps(state['chart_data_metadata'], indent=2)}

    NOTE: Large dataset detected - metadata shown above. During execution, the FULL dataset 
    will be available as 'chart_data' dictionary in the execution environment.
    Your code should use: chart_data['column_name'] to access complete data arrays.

    ⚠️ TIMEZONE WARNING:
    Date columns contain ISO 8601 timestamps with UTC timezone (ending in 'Z').
    You MUST remove timezone before using .dt.to_period() or you'll get errors.
    Use this exact code:
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        if hasattr(df['date'].dtype, 'tz') and df['date'].dtype.tz is not None:
            df['date'] = df['date'].dt.tz_localize(None)
    
    Visual Parameters:
    {json.dumps(state['chart_params'], indent=2)}

    Output Path: {output_path}

    Create a professional {state['chart_type']} visualization."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    response = llm.invoke(messages)

    code = parse_llm_code_response(response.content)

    state["code"] = code
    add_ai_message(state, "🖥️ Code synthesized")

    return state


def execute_visualization(state: ChartState) -> ChartState:
    """Execute the matplotlib. code safely."""

    print("🔁 Executing visualization code...")

    try:
        output_dir = Path(os.getenv("OUTPUT_DIR", "outputs"))
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / Path(state["output_path"]).name

        exec_globals = {
            "plt": plt,
            "pd": pd,
            "np": np,
            "matplotlib": matplotlib,
            "chart_data": state.get("chart_data_full", {}),
        }

        exec(state["code"], exec_globals)

        state["image_path"] = str(output_path)
        state["messages"].append(
            AIMessage(content="✅ Visualization executed successfully")
        )
        state["error"] = ""
    except Exception as e:
        state["error"] = str(e)
        increment_retry_count(state)
        add_ai_message(state, f"❌ Execution setup error: {str(e)}")

    return state


def repair_code(state: ChartState) -> ChartState:
    """
    Intelligent code repair using error context.
    """
    print(f"🔁 Fixing error (attempt {state['retry_count']})...")

    llm = get_coder_llm()

    system_prompt = """You are a debugging expert for matplotlib code. Fix the error while preserving the intent.

⚠️ CRITICAL - Data Format (READ THIS FIRST):
The 'chart_data' variable is a DICTIONARY (NOT a DataFrame):
  chart_data = {"date": [...], "amount": [...], "category": [...]}

🚨 MANDATORY FIRST LINE OF CODE:
  df = pd.DataFrame(chart_data)

NEVER modify chart_data directly! NEVER use chart_data['column'] = ... 
ONLY work with the df DataFrame after conversion.

Common error: "'Index' object has no attribute 'dt'" or "'DatetimeIndex' object has no attribute 'dt'" or "Can only use .dt accessor with datetimelike values"
This happens when you do: chart_data['date'] = pd.to_datetime(chart_data['date'])
The problem: This creates a DatetimeIndex/Index object, not a DataFrame column!
The fix: Convert to DataFrame FIRST, then modify columns:
  df = pd.DataFrame(chart_data)  # ✅ Must be first
  df['date'] = pd.to_datetime(df['date'], errors='coerce')  # ✅ Now it's a Series
  # Verify dtype before using .dt
  if df['date'].dtype == 'object':  # If still object, try harder
      df['date'] = pd.to_datetime(df['date'], infer_datetime_format=True, errors='coerce')
  df['month'] = df['date'].dt.to_period('M')  # ✅ .dt works on datetime64 Series

DO NOT use pandas methods directly on chart_data dictionary!

🔧 If error says "Can only use .dt accessor with datetimelike values":
This means the date column has a TIMEZONE (UTC from ISO 8601 format).
You MUST remove it. Use this EXACT code pattern:

  df = pd.DataFrame(chart_data)
  df['date'] = pd.to_datetime(df['date'], errors='coerce')
  # MANDATORY: Remove timezone
  if hasattr(df['date'].dtype, 'tz') and df['date'].dtype.tz is not None:
      df['date'] = df['date'].dt.tz_localize(None)
  # Now .dt accessor works
  df['month'] = df['date'].dt.to_period('M')

The dates in this dataset are ISO 8601 format ("2025-11-18T05:16:39.819Z") which includes
UTC timezone. pandas parses them as datetime64[ns, UTC]. You CANNOT use .dt.to_period() 
on timezone-aware datetimes without removing the timezone first!

Common issues to check:
- Trying to use .dt on a list (need to convert to DataFrame first)
- Missing imports (especially pandas)
- Incorrect data structure access
- Wrong function parameters
- Style/theme compatibility
- Figure/axis management

Return ONLY the corrected Python code."""

    user_prompt = f"""
Original Code:
```python
{state['code']}
```

Error Message:
{state['error']}

Data Structure:
{json.dumps(state["chart_data_metadata"], indent=2)}

NOTE: Large dataset detected - metadata shown above. During execution, the FULL dataset
will be available as 'chart_data' dictionary in the execution environment.
Your code should use: chart_data['column_name'] to access complete data arrays.

⚠️ TIMEZONE WARNING: Date columns contain ISO 8601 timestamps with UTC timezone (ending in 'Z').
You MUST remove timezone before using .dt.to_period() or you'll get errors.
Use this exact code:
  df['date'] = pd.to_datetime(df['date'], errors='coerce')
  if hasattr(df['date'].dtype, 'tz') and df['date'].dtype.tz is not None:
      df['date'] = df['date'].dt.tz_localize(None)

Fix the code to resolve this error while maintaining the visualization quality."""

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

    response = llm.invoke(messages)

    code = parse_llm_code_response(response.content)

    state["code"] = code
    add_ai_message(state, f"🔧 Code repaired (attempt {state['retry_count']})")

    return state
