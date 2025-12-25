"""
Validation functions for cleaned financial data
"""

import pandas as pd
from agents.cleaning.models import REQUIRED_COLUMNS, RequiredColumnsModel


def validate_cleaned_data(df: pd.DataFrame) -> dict:
    """
    Validate the cleaned data against the standard schema.

    Args:
        df: Cleaned DataFrame to validate

    Returns:
        Dictionary containing validation results with errors, warnings, and stats
    """
    validation_results = {
        "is_valid": True,
        "errors": [],
        "warnings": [],
        "stats": {},
    }

    if df is None:
        validation_results["is_valid"] = False
        validation_results["errors"].append("No cleaned data available")
        return validation_results

    _validate_required_columns(df, validation_results)
    _validate_data_types(df, validation_results)
    _validate_null_values(df, validation_results)
    _validate_transaction_types(df, validation_results)
    _validate_amounts(df, validation_results)
    _validate_column_count(df, validation_results)

    validation_results["stats"] = generate_statistics(df)
    return validation_results


def _validate_required_columns(df: pd.DataFrame, validation_results: dict) -> None:
    """Check if all required columns are present."""
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        validation_results["is_valid"] = False
        validation_results["errors"].append(
            f"Missing required columns: {', '.join(missing_cols)}"
        )


def _validate_data_types(df: pd.DataFrame, validation_results: dict) -> None:
    """Validate data types for each column."""
    for col in RequiredColumnsModel.model_fields:
        if col not in df.columns:
            continue

        if col == "date":
            _validate_date_column(df, col, validation_results)
        elif col == "amount":
            _validate_amount_dtype(df, col, validation_results)


def _validate_date_column(df: pd.DataFrame, col: str, validation_results: dict) -> None:
    """Validate date column format."""
    actual_dtype = str(df[col].dtype)

    if df[col].dtype == "object":
        _check_date_format_samples(df, col, validation_results)
    else:
        validation_results["warnings"].append(
            f"Date column should be string type (YYYY-MM-DD), got {actual_dtype}"
        )


def _check_date_format_samples(
    df: pd.DataFrame, col: str, validation_results: dict
) -> None:
    """Check a sample of dates for proper format."""
    sample_dates = df[col].dropna().head(5)
    for date_str in sample_dates:
        if not isinstance(date_str, str) or len(date_str) != 10:
            validation_results["warnings"].append(
                f"Date format issue: expected YYYY-MM-DD, got '{date_str}'"
            )
            break


def _validate_amount_dtype(
    df: pd.DataFrame, col: str, validation_results: dict
) -> None:
    """Validate amount column is numeric."""
    if not pd.api.types.is_numeric_dtype(df[col]):
        actual_dtype = str(df[col].dtype)
        validation_results["errors"].append(
            f"Column '{col}' must be numeric (got {actual_dtype})"
        )
        validation_results["is_valid"] = False


def _validate_null_values(df: pd.DataFrame, validation_results: dict) -> None:
    """Check for null values in required columns."""
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            continue

        null_count = df[col].isnull().sum()
        if null_count > 0:
            validation_results["warnings"].append(
                f"Column '{col}' has {null_count} null values"
            )


def _validate_transaction_types(df: pd.DataFrame, validation_results: dict) -> None:
    """Validate transaction_type values are valid."""
    if "transaction_type" not in df.columns:
        return

    valid_types = {"income", "expense"}
    invalid_types = set(df["transaction_type"].dropna().unique()) - valid_types
    if invalid_types:
        validation_results["errors"].append(
            f"Invalid transaction_type values: {', '.join(map(str, invalid_types))}"
        )
        validation_results["is_valid"] = False


def _validate_amounts(df: pd.DataFrame, validation_results: dict) -> None:
    """Validate amounts are positive."""
    if "amount" not in df.columns:
        return

    if not pd.api.types.is_numeric_dtype(df["amount"]):
        return

    negative_amounts = (df["amount"] < 0).sum()
    if negative_amounts > 0:
        validation_results["errors"].append(
            f"Found {negative_amounts} negative amounts - all amounts must be positive"
        )
        validation_results["is_valid"] = False


def _validate_column_count(df: pd.DataFrame, validation_results: dict) -> None:
    """Validate the expected column count."""
    if len(df.columns) != 7:
        validation_results["warnings"].append(
            f"Expected exactly 7 columns, got {len(df.columns)}: {list(df.columns)}"
        )


def generate_statistics(df: pd.DataFrame) -> dict:
    """
    Generate summary statistics for the cleaned data.

    Args:
        df: Cleaned DataFrame

    Returns:
        Dictionary containing summary statistics
    """
    stats = {
        "total_rows": len(df),
        "total_income": (
            len(df[df["transaction_type"] == "income"])
            if "transaction_type" in df.columns
            else 0
        ),
        "total_expenses": (
            len(df[df["transaction_type"] == "expense"])
            if "transaction_type" in df.columns
            else 0
        ),
        "date_range": (
            f"{df['date'].min()} to {df['date'].max()}"
            if "date" in df.columns and len(df) > 0
            else "N/A"
        ),
        "total_amount": (
            float(df["amount"].sum())
            if "amount" in df.columns and pd.api.types.is_numeric_dtype(df["amount"])
            else 0
        ),
        "unique_merchants": (
            int(df["merchant"].nunique()) if "merchant" in df.columns else 0
        ),
        "unique_accounts": (
            int(df["account"].nunique()) if "account" in df.columns else 0
        ),
        "unique_categories": (
            int(df["category"].nunique()) if "category" in df.columns else 0
        ),
        "columns": list(df.columns),
    }
    return stats


def print_validation_results(validation_results: dict) -> None:
    """
    Print validation results in a formatted way.

    Args:
        validation_results: Dictionary containing validation results
    """
    print("📋 Validation Results:")
    if validation_results["is_valid"]:
        print("   ✅ All validations passed!\n")
    else:
        print("   ❌ Validation failed!\n")

    if validation_results["errors"]:
        print("   Errors:")
        for error in validation_results["errors"]:
            print(f"   ❌ {error}")
        print()

    if validation_results["warnings"]:
        print("   Warnings:")
        for warning in validation_results["warnings"]:
            print(f"   ⚠️  {warning}")
        print()

    print("📊 Summary Statistics:")
    for key, value in validation_results["stats"].items():
        print(f"   {key}: {value}")
    print()
