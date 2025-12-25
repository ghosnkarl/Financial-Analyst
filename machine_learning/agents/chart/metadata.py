"""
Data metadata utilities for the Chart Generation Agent
"""


def _infer_column_type(values: list) -> str:
    """Infer data type from column values."""

    non_null = [v for v in values if v is not None]

    if not non_null:
        return "null"

    sample_value = non_null[0]
    if isinstance(sample_value, bool):
        return "boolean"
    elif isinstance(sample_value, int):
        return "integer"
    elif isinstance(sample_value, float):
        return "float"
    elif isinstance(sample_value, str):
        return "string"
    else:
        return "object"


def _compute_column_stats(values: list) -> dict:
    """Compute basic statistics for a column."""
    non_null = [v for v in values if v is not None]

    stats = {
        "count": len(non_null),
        "null_count": len(values) - len(non_null),
    }

    if (
        non_null
        and isinstance(non_null[0], (int, float))
        and not isinstance(non_null[0], bool)
    ):
        try:
            stats["min"] = min(non_null)
            stats["max"] = max(non_null)
            stats["mean"] = round(sum(non_null) / len(non_null), 2)
        except Exception as e:
            stats["error"] = str(e)

    elif non_null and isinstance(non_null[0], str):
        unique_vals = set(non_null)
        stats["unique_count"] = len(unique_vals)
        if len(unique_vals) <= 10:
            stats["unique_values"] = sorted(unique_vals)[:10]

    return stats


def create_metadata(data: dict, sample_size: int = 5) -> dict:
    """
    Create lightweight metadata summary from data dictionary.

    Args:
        data: Dictionary with column_name -> [values] structure
        sample_size: Number of sample rows to include (default: 5)

    Returns:
        Metadata dictionary with schema, sample, and statistics
    """
    if not data:
        return {}

    first_key = list(data.keys())[0]
    is_columnar = isinstance(data[first_key], list)

    if not is_columnar:
        return data

    row_count = len(data[first_key])

    metadata = {
        "structure": "columnar",
        "columns": list(data.keys()),
        "shape": {"rows": row_count, "columns": len(data.keys())},
        "sample_rows": {col: data[col][:sample_size] for col in data.keys()},
        "data_types": {col: _infer_column_type(data[col]) for col in data.keys()},
        "statistics": {col: _compute_column_stats(data[col]) for col in data.keys()},
    }
    return metadata
