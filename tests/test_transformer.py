"""
test_transformer.py
-------------------
Unit tests for the DataTransformer.
Tests run without requiring API keys or external connections.
"""

import pytest
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from pipeline.transformer import DataTransformer


@pytest.fixture
def sample_df():
    """Sample transaction data for testing."""
    return pd.DataFrame({
        'transaction_id':    ['TXN001', 'TXN002', 'TXN003', 'TXN004'],
        'account_id':        ['ACC001', 'ACC002', 'ACC003', 'ACC004'],
        'amount':            [125.50,   47000.00,  'INVALID', None],
        'currency':          ['USD',    'USD',     'USD',     'USD'],
        'transaction_date':  ['2026-04-01'] * 4,
        'transaction_time':  ['14:23:00', '03:17:00', '10:00:00', '09:00:00'],
        'merchant_name':     ['Amazon', 'Wire Transfer', 'Starbucks', 'Walmart'],
        'merchant_category': ['E-COMMERCE', 'WIRE', 'FOOD', 'RETAIL'],
        'country':           ['US', 'OVERSEAS', 'US', 'US'],
        'status':            ['completed', 'pending', 'completed', 'completed'],
    })


class TestDataTransformer:

    def test_transform_returns_dataframe(self, sample_df):
        transformer = DataTransformer()
        result_df, issues = transformer.transform(sample_df)
        assert isinstance(result_df, pd.DataFrame)

    def test_invalid_amount_flagged(self, sample_df):
        transformer = DataTransformer()
        _, issues = transformer.transform(sample_df)
        amount_issues = [i for i in issues if i['issue_type'] == 'INVALID_AMOUNT']
        assert len(amount_issues) == 1
        assert amount_issues[0]['transaction_id'] == 'TXN003'

    def test_null_amount_flagged(self, sample_df):
        transformer = DataTransformer()
        _, issues = transformer.transform(sample_df)
        null_issues = [i for i in issues if i['issue_type'] == 'NULL_CRITICAL_FIELD']
        assert len(null_issues) >= 1

    def test_off_hours_detection(self, sample_df):
        """Transactions at 3 AM should be flagged as off-hours."""
        transformer = DataTransformer()
        result_df, _ = transformer.transform(sample_df)
        # TXN002 is at 03:17 — should be flagged as off-hours
        txn002 = result_df[result_df['transaction_id'] == 'TXN002']
        assert txn002['is_off_hours'].values[0] == True

    def test_overseas_detection(self, sample_df):
        """Overseas transactions should be flagged."""
        transformer = DataTransformer()
        result_df, _ = transformer.transform(sample_df)
        txn002 = result_df[result_df['transaction_id'] == 'TXN002']
        assert txn002['is_overseas'].values[0] == True

    def test_risk_score_calculation(self, sample_df):
        """High-value overseas off-hours transaction should have high risk score."""
        transformer = DataTransformer()
        result_df, _ = transformer.transform(sample_df)
        # TXN002: high_value(2) + overseas(2) + off_hours(3) = 7
        txn002 = result_df[result_df['transaction_id'] == 'TXN002']
        assert txn002['risk_score'].values[0] >= 5

    def test_pipeline_metadata_added(self, sample_df):
        """Pipeline metadata columns should be added."""
        transformer = DataTransformer()
        result_df, _ = transformer.transform(sample_df)
        assert 'pipeline_run_ts' in result_df.columns
        assert 'pipeline_version' in result_df.columns

    def test_normal_transaction_low_risk(self, sample_df):
        """Normal daytime domestic transaction should have low risk score."""
        transformer = DataTransformer()
        result_df, _ = transformer.transform(sample_df)
        txn001 = result_df[result_df['transaction_id'] == 'TXN001']
        assert txn001['risk_score'].values[0] <= 2
