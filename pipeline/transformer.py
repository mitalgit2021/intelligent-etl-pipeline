"""
transformer.py
--------------
Transform layer of the ETL pipeline.
Cleans, standardizes, and enriches raw financial transaction data.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DataTransformer:
    """
    Transforms raw financial transaction data into a clean,
    standardized format ready for AI validation and loading.
    """

    def transform(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
        """
        Apply all transformation steps.
        Returns (clean_df, list_of_issues)
        """
        issues = []
        df = df.copy()

        df, amount_issues   = self._clean_amounts(df)
        df, null_issues     = self._handle_nulls(df)
        df, date_issues     = self._standardize_dates(df)
        df                  = self._add_derived_fields(df)

        issues = amount_issues + null_issues + date_issues
        logger.info(f"Transformation complete. {len(df)} records. {len(issues)} issues found.")
        return df, issues

    def _clean_amounts(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
        """Convert amount column to numeric, flag non-numeric values."""
        issues = []
        df['amount_original'] = df['amount']
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce')

        invalid_mask = df['amount'].isna() & df['amount_original'].notna()
        for idx in df[invalid_mask].index:
            issues.append({
                'transaction_id': df.loc[idx, 'transaction_id'],
                'issue_type': 'INVALID_AMOUNT',
                'description': f"Non-numeric amount value: '{df.loc[idx, 'amount_original']}'"
            })
        return df, issues

    def _handle_nulls(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
        """Identify and handle NULL values in critical fields."""
        issues = []
        critical_fields = ['transaction_id', 'account_id', 'amount', 'transaction_date']

        for field in critical_fields:
            null_rows = df[df[field].isna()]
            for idx in null_rows.index:
                issues.append({
                    'transaction_id': df.loc[idx, 'transaction_id'],
                    'issue_type': 'NULL_CRITICAL_FIELD',
                    'description': f"NULL value in critical field: {field}"
                })
        return df, issues

    def _standardize_dates(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
        """Standardize date formats and extract time components."""
        issues = []
        try:
            df['transaction_date'] = pd.to_datetime(df['transaction_date'])
            df['transaction_hour'] = pd.to_datetime(
                df['transaction_time'], format='%H:%M:%S'
            ).dt.hour
            df['is_off_hours'] = df['transaction_hour'].apply(
                lambda h: h < 6 or h > 22 if pd.notna(h) else False
            )
        except Exception as e:
            issues.append({
                'transaction_id': 'BATCH',
                'issue_type': 'DATE_PARSE_ERROR',
                'description': str(e)
            })
        return df, issues

    def _add_derived_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived fields that enrich the data for downstream analysis."""
        # Flag high-value transactions
        df['is_high_value'] = df['amount'] > 10000

        # Flag overseas transactions
        df['is_overseas'] = df['country'] != 'US'

        # Risk score (simple rule-based — AI layer adds intelligence on top)
        df['risk_score'] = 0
        df.loc[df['is_high_value'], 'risk_score']  += 2
        df.loc[df['is_overseas'], 'risk_score']    += 2
        df.loc[df['is_off_hours'], 'risk_score']   += 3
        df.loc[df['merchant_category'] == 'UNKNOWN', 'risk_score'] += 3

        # Pipeline metadata
        df['pipeline_run_ts'] = datetime.now().isoformat()
        df['pipeline_version'] = '1.0.0'

        return df
