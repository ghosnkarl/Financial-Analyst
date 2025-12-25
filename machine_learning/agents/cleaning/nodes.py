"""
LangGraph workflow nodes for the Financial Data Cleaning Agent
"""

import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd
from agents.cleaning.models import REQUIRED_COLUMNS, CleaningState, RequiredColumnsModel
from agents.cleaning.validators import print_validation_results, validate_cleaned_data
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..common import (
    add_ai_message,
    get_coder_llm,
    get_llm,
    increment_retry_count,
    parse_llm_code_response,
    parse_llm_json_response,
)


def load_csv(state: CleaningState) -> CleaningState:
    """Load and preview the input CSV file."""
    print(f"\n{'='*60}")
    print(f"📂 Loading CSV: {state['input_file']}")
    print(f"{'='*60}\n")

    try:
        # Try to detect delimiter automatically
        df = pd.read_csv(state["input_file"], sep=None, engine="python")
        state["raw_data"] = df

        # Create preview
        preview = {
            "shape": df.shape,
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "sample_rows": df.head(10).to_dict(orient="records"),
            "null_counts": df.isnull().sum().to_dict(),
        }
        state["preview_data"] = preview

        # Display preview
        print("📊 CSV Preview (first 10 rows):")
        print(f"\n{df.head(10).to_string()}\n")
        print("\n📋 Dataset Info:")
        print(f"   Rows: {df.shape[0]}")
        print(f"   Columns: {df.shape[1]}")
        print(f"   Column names: {', '.join(df.columns)}\n")

        state["messages"].append(
            AIMessage(content=f"✅ Loaded {df.shape[0]} rows and {df.shape[1]} columns")
        )

    except Exception as e:
        error_msg = f"Failed to load CSV: {str(e)}"
        state["error"] = error_msg
        state["messages"].append(AIMessage(content=f"❌ Error loading CSV: {str(e)}"))
        # Initialize preview_data with empty structure to prevent KeyError
        state["preview_data"] = {
            "shape": (0, 0),
            "columns": [],
            "dtypes": {},
            "sample_rows": [],
            "null_counts": {},
        }
        print(f"\n❌ Error: {error_msg}\n")

    return state


def analyze_structure(state: CleaningState) -> CleaningState:
    """Use LLM to analyze CSV structure and propose column mapping."""
    print(f"\n{'='*60}")
    print("🔍 Analyzing CSV structure with LLM...")
    print(f"{'='*60}\n")

    # Skip if there was an error loading the CSV
    if state.get("error") or state["raw_data"] is None:
        print("⏭️  Skipping analysis due to previous error\n")
        return state

    llm = get_llm()

    system_prompt = """You are a financial data analysis expert. Analyze the CSV structure and map columns to a standard schema.

Target Schema (ONLY these 7 columns):
- date: Transaction date (YYYY-MM-DD format)
- description: Very short description of the transaction (keep it concise, 2-4 words max)
- amount: Transaction amount (float, ALWAYS POSITIVE - use absolute value)
- transaction_type: Either 'income' or 'expense'
- merchant: Merchant/payee name (where the transaction occurred)
- account: Account name (e.g., "Cash USD", "Neo Bank USD", "Credit Card")
- category: Transaction category (e.g., "Groceries", "Restaurant", "Fuel", "Income", "Salary")

Respond in JSON format:
{
    "column_mapping": {
        "source_column_name": "target_column_name",
        ...
    },
    "transformations_needed": {
        "column_name": "description of transformation needed",
        ...
    },
    "data_quality_issues": [
        "list of any issues found"
    ],
    "confidence": "high/medium/low"
}

Consider:
1. Column names that might indicate dates (date, timestamp, transaction_date, etc.)
2. Columns for amounts/values (amount, value, total, debit, credit, etc.)
3. Description fields (description, merchant, payee, memo, etc.)
4. Category fields (category, type, classification, etc.)
5. Whether amounts need sign conversion (separate debit/credit columns, etc.)
6. Date format standardization needs
"""

    user_prompt = f"""
Analyze this CSV structure:

Columns: {state['preview_data']['columns']}
Data types: {json.dumps(state['preview_data']['dtypes'], indent=2)}
Sample data (first 10 rows):
{json.dumps(state['preview_data']['sample_rows'], indent=2, default=str)}
Null counts: {json.dumps(state['preview_data']['null_counts'], indent=2)}

Map these columns to the standard financial transaction schema.
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    response = llm.invoke(messages)

    try:
        analysis = parse_llm_json_response(response.content)

        state["column_mapping"] = analysis.get("column_mapping", {})
        state["metadata"] = {
            "transformations_needed": analysis.get("transformations_needed", {}),
            "data_quality_issues": analysis.get("data_quality_issues", []),
            "confidence": analysis.get("confidence", "unknown"),
            "timestamp": datetime.now().isoformat(),
        }

        # Display analysis results
        print("🗺️  Proposed Column Mapping:")
        for source, target in state["column_mapping"].items():
            print(f"   {source} → {target}")

        print("\n🔧 Transformations Needed:")
        for col, transform in state["metadata"]["transformations_needed"].items():
            print(f"   {col}: {transform}")

        if state["metadata"]["data_quality_issues"]:
            print("\n⚠️  Data Quality Issues:")
            for issue in state["metadata"]["data_quality_issues"]:
                print(f"   - {issue}")

        print(f"\n📊 Confidence Level: {state['metadata']['confidence']}")

        state["messages"].append(
            AIMessage(
                content=f"✅ Analysis complete - {len(state['column_mapping'])} columns mapped"
            )
        )

    except Exception as e:
        state["error"] = f"Structure analysis error: {str(e)}"
        state["messages"].append(AIMessage(content=f"❌ Analysis error: {str(e)}"))

    return state


def generate_transformation_code(state: CleaningState) -> CleaningState:
    """Generate pandas transformation code using LLM."""
    print(f"\n{'='*60}")
    print("💻 Generating transformation code...")
    print(f"{'='*60}\n")

    # Skip if there was a previous error
    if state.get("error"):
        print("⏭️  Skipping code generation due to previous error\n")
        return state

    llm = get_coder_llm()

    system_prompt = """You are a pandas expert. Generate transformation code to clean financial CSV data.

Requirements:
1. Input DataFrame is available as 'df'
2. Create ONLY these 7 columns in the final output:
   - date: String in YYYY-MM-DD format (e.g., "2024-12-31") - NO time component, NO timezone
   - description: Very short text (2-4 words, extract from note/category/description fields, keep it concise)
   - amount: Float ALWAYS POSITIVE (use absolute value - abs() function)
   - transaction_type: Either 'income' or 'expense'
   - merchant: Merchant/payee name (from payee column or similar)
   - account: Account name (e.g., "Cash USD", "Neo Bank USD", "Credit Card")
   - category: Transaction category (e.g., "Groceries", "Restaurant", "Fuel", "Income", "Salary")
3. Important transformation rules:
   - Date MUST be converted to string format YYYY-MM-DD (use .dt.strftime('%Y-%m-%d') after parsing)
   - Amount MUST ALWAYS BE POSITIVE - use abs() to get absolute value regardless of income/expense
   - Description should be SHORT (combine category and note if needed, but keep it 2-4 words)
   - Remove ALL other columns - only keep the 7 required columns
   - Handle missing values appropriately (empty string for description/merchant/account/category if missing)
4. Remove any rows with null dates or amounts
5. Sort by date ascending
6. Return ONLY the 7 columns as 'cleaned_df'

CRITICAL DATE FORMATTING:
- Parse dates with pd.to_datetime(errors='coerce')
- Remove timezone if present: .dt.tz_localize(None)
- Convert to string: .dt.strftime('%Y-%m-%d')
- Final date column should be object/string type with format YYYY-MM-DD

Example date transformation:
```python
df['date'] = pd.to_datetime(df['date'], errors='coerce')
if hasattr(df['date'].dtype, 'tz') and df['date'].dtype.tz is not None:
    df['date'] = df['date'].dt.tz_localize(None)
df['date'] = df['date'].dt.strftime('%Y-%m-%d')
```

CRITICAL AMOUNT FORMATTING:
- Amount column MUST ALWAYS be positive (non-negative)
- Use abs() function to convert all amounts to absolute values
- This applies to BOTH income and expense transactions
- Example: df['amount'] = df['amount'].abs()

OTHER REQUIREMENTS:
- DO NOT use plt or any plotting libraries
- DO NOT save the file - just prepare 'cleaned_df'
- Handle errors gracefully with try/except
- Preserve original data in 'df', work on a copy
- Convert amount to numeric with errors='coerce'
- Final DataFrame MUST have EXACTLY 7 columns: date, description, amount, transaction_type, merchant, account, category

Return ONLY executable Python code."""

    user_prompt = f"""
Original columns: {state['preview_data']['columns']}
Column mapping: {json.dumps(state['column_mapping'], indent=2)}
Transformations needed: {json.dumps(state['metadata']['transformations_needed'], indent=2)}

Sample data:
{json.dumps(state['preview_data']['sample_rows'][:3], indent=2, default=str)}

Generate code to transform this data to the standard schema:
{RequiredColumnsModel.model_json_schema()}

Required columns: {', '.join(REQUIRED_COLUMNS)}
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    response = llm.invoke(messages)

    code = parse_llm_code_response(response.content)
    state["transformation_code"] = code

    # Display generated code
    print("📝 Generated Transformation Code:")
    print(f"\n{'-'*60}")
    print(code)
    print(f"{'-'*60}\n")

    add_ai_message(state, "✅ Transformation code generated")

    return state


def execute_transformation(state: CleaningState) -> CleaningState:
    """Execute the transformation code safely."""
    print(f"\n{'='*60}")
    print("⚙️  Executing transformation...")
    print(f"{'='*60}\n")

    try:
        # Create execution environment
        exec_globals = {
            "pd": pd,
            "df": state["raw_data"].copy(),
            "datetime": datetime,
        }

        # Execute the transformation code
        exec(state["transformation_code"], exec_globals)

        # Get the cleaned DataFrame
        if "cleaned_df" not in exec_globals:
            raise ValueError("Transformation code did not produce 'cleaned_df'")

        cleaned_df = exec_globals["cleaned_df"]
        state["cleaned_data"] = cleaned_df

        # Display results
        print("✅ Transformation successful!\n")
        print("📊 Cleaned Data Preview (first 10 rows):")
        print(f"\n{cleaned_df.head(10).to_string()}\n")
        print("\n📋 Cleaned Dataset Info:")
        print(f"   Rows: {cleaned_df.shape[0]}")
        print(f"   Columns: {cleaned_df.shape[1]}")
        print(f"   Column names: {', '.join(cleaned_df.columns)}\n")

        add_ai_message(
            state, f"✅ Transformation executed - {cleaned_df.shape[0]} rows produced"
        )
        state["error"] = ""

    except Exception as e:
        state["error"] = str(e)
        increment_retry_count(state)
        add_ai_message(state, f"❌ Execution error: {str(e)}")
        print(f"❌ Error during execution: {str(e)}\n")

    return state


def repair_transformation_code(state: CleaningState) -> CleaningState:
    """Use LLM to fix transformation code errors."""
    print(f"\n{'='*60}")
    print(f"🔧 Fixing transformation code (attempt {state['retry_count']})...")
    print(f"{'='*60}\n")

    llm = get_coder_llm()

    system_prompt = """You are a pandas debugging expert. Fix the transformation code error.

Common issues:
- Column name mismatches (case sensitivity, extra spaces)
- Data type conversion errors
- Missing value handling
- Date parsing issues
- Incorrect variable names

Return ONLY the corrected Python code."""

    user_prompt = f"""
Original Code:
```python
{state['transformation_code']}
```

Error Message:
{state['error']}

Sample Data:
{json.dumps(state['preview_data']['sample_rows'][:3], indent=2, default=str)}

Fix the code to resolve this error."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    response = llm.invoke(messages)
    code = parse_llm_code_response(response.content)

    state["transformation_code"] = code

    print("📝 Repaired Code:")
    print(f"\n{'-'*60}")
    print(code)
    print(f"{'-'*60}\n")

    add_ai_message(state, f"🔧 Code repaired (attempt {state['retry_count']})")

    return state


def validate_output(state: CleaningState) -> CleaningState:
    """Validate the cleaned data against the standard schema."""
    print(f"\n{'='*60}")
    print("✓ Validating cleaned data...")
    print(f"{'='*60}\n")

    validation_results = validate_cleaned_data(state["cleaned_data"])
    state["validation_results"] = validation_results

    # Display validation results
    print_validation_results(validation_results)

    state["messages"].append(
        AIMessage(
            content=f"✅ Validation complete - {'Valid' if validation_results['is_valid'] else 'Invalid'}"
        )
    )

    return state


def save_output(state: CleaningState) -> CleaningState:
    """Save the cleaned CSV and summary report."""
    print(f"\n{'='*60}")
    print("💾 Saving results...")
    print(f"{'='*60}\n")

    if state["cleaned_data"] is None:
        state["error"] = "No cleaned data to save"
        return state

    try:
        # Ensure output directory exists
        output_path = Path(state["output_file"])
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Save cleaned CSV
        state["cleaned_data"].to_csv(state["output_file"], index=False)
        print(f"✅ Cleaned CSV saved to: {state['output_file']}")

        # Create summary report
        report_file = state["output_file"].replace(".csv", "_report.txt")
        with open(report_file, "w") as f:
            f.write("Financial Data Cleaning Report\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Input file: {state['input_file']}\n")
            f.write(f"Output file: {state['output_file']}\n")
            f.write(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write("Column Mapping:\n")
            for source, target in state["column_mapping"].items():
                f.write(f"  {source} → {target}\n")
            f.write("\n")

            f.write("Transformations Applied:\n")
            for col, transform in state["metadata"]["transformations_needed"].items():
                f.write(f"  {col}: {transform}\n")
            f.write("\n")

            if state["metadata"]["data_quality_issues"]:
                f.write("Data Quality Issues:\n")
                for issue in state["metadata"]["data_quality_issues"]:
                    f.write(f"  - {issue}\n")
                f.write("\n")

            f.write("Validation Results:\n")
            f.write(f"  Valid: {state['validation_results']['is_valid']}\n")
            if state["validation_results"]["errors"]:
                f.write("  Errors:\n")
                for error in state["validation_results"]["errors"]:
                    f.write(f"    - {error}\n")
            if state["validation_results"]["warnings"]:
                f.write("  Warnings:\n")
                for warning in state["validation_results"]["warnings"]:
                    f.write(f"    - {warning}\n")
            f.write("\n")

            f.write("Summary Statistics:\n")
            for key, value in state["validation_results"]["stats"].items():
                f.write(f"  {key}: {value}\n")

        print(f"✅ Summary report saved to: {report_file}\n")

        state["messages"].append(AIMessage(content="✅ Files saved successfully"))

    except Exception as e:
        state["error"] = f"Failed to save output: {str(e)}"
        state["messages"].append(AIMessage(content=f"❌ Save error: {str(e)}"))

    return state
