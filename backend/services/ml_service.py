"""
ML service for integrating with cleaning and analysis agents
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
from config import settings
from fastapi import HTTPException

# Add ML directory to path
sys.path.append(str(settings.ml_dir))

from agents.cleaning.agent import FinancialDataCleaner
from agents.unified import UnifiedFinancialAgent


class MLService:
    """Service for ML agent operations"""

    def __init__(self):
        self.cleaner: Optional[FinancialDataCleaner] = None
        self.unified_agent: Optional[UnifiedFinancialAgent] = None

    def get_cleaner(self) -> FinancialDataCleaner:
        """Get or create cleaning agent instance"""
        if self.cleaner is None:
            self.cleaner = FinancialDataCleaner()
        return self.cleaner

    def get_unified_agent(self) -> UnifiedFinancialAgent:
        """Get or create unified agent instance"""
        if self.unified_agent is None:
            self.unified_agent = UnifiedFinancialAgent()
        return self.unified_agent

    def clean_csv_file(self, input_file: str, output_file: str) -> Dict:
        """
        Clean CSV file using the cleaning agent

        Args:
            input_file: Path to input CSV file
            output_file: Path to save cleaned CSV file

        Returns:
            Cleaning result dictionary

        Raises:
            HTTPException: If cleaning fails
        """
        cleaner = self.get_cleaner()

        # Run cleaning
        result = cleaner.clean_csv(input_file=input_file, output_file=output_file)

        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail=f"Cleaning failed: {result.get('error', 'Unknown error')}",
            )

        # Verify cleaned file was created
        if not Path(output_file).exists():
            raise HTTPException(
                status_code=500,
                detail="Cleaning agent did not create output file",
            )

        return result

    def query_financial_data(self, query: str, financial_data: Dict) -> Dict:
        """
        Process query through unified ML agent

        Args:
            query: User query
            financial_data: Financial data dictionary

        Returns:
            Query result dictionary

        Raises:
            HTTPException: If query processing fails
        """
        try:
            agent = self.get_unified_agent()
            result = agent.process(query, financial_data)
            return result
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error processing query: {str(e)}"
            )

    def load_csv_as_dict(self, file_path: str) -> Dict:
        """
        Load CSV file and convert to dictionary format for ML agents

        Args:
            file_path: Path to CSV file

        Returns:
            Dictionary with columns as keys and lists as values
        """
        df = pd.read_csv(file_path)
        return df.to_dict(orient="list")
