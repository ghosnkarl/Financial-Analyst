"""
Financial Data Cleaning Agent - CLI Entry Point

Features:
- Automatic CSV structure analysis
- LLM-powered column mapping and transformation
- Safe code execution with validation
- Standard schema enforcement
- Interactive workflow with visibility
"""

import argparse
import os
import sys

from agents.cleaning import FinancialDataCleaner


def main():
    """CLI entry point for the Financial Data Cleaning Agent"""
    parser = argparse.ArgumentParser(
        description="Clean financial CSV files to a standard format"
    )
    parser.add_argument("input_file", help="Path to input CSV file")
    parser.add_argument(
        "-o", "--output", help="Path to output CSV file (optional)", default=None
    )

    args = parser.parse_args()

    # Verify input file exists
    if not os.path.exists(args.input_file):
        print(f"❌ Error: Input file '{args.input_file}' not found")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("🧹 Financial Data Cleaning Agent")
    print("=" * 60)

    cleaner = FinancialDataCleaner()
    result = cleaner.clean_csv(args.input_file, args.output)

    print("\n" + "=" * 60)
    print("📊 FINAL RESULTS")
    print("=" * 60)

    if result["success"]:
        print(f"\n✅ SUCCESS! Cleaned data saved to: {result['output_file']}")
    else:
        print("\n❌ FAILED! See errors above.")
        if result["error"]:
            print(f"   Error: {result['error']}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
