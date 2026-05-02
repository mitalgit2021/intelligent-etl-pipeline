"""
rule_validator.py
-----------------
Traditional rule-based data validation.
These are the hardcoded checks that run BEFORE the AI layer.
AI layer then catches what rules miss.
"""

import pandas as pd
import logging

logger = logging.getLogger(__name__)


class RuleValidator:
    """
    Traditional rule-based validation.
    Fast, deterministic, catches obvious issues.
    AI layer handles the subtle, contextual ones.
    """

    def validate(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
        """
        Run all rule-based validations.
        Returns (df_with_flags, list_of_violations)
        """
        violations = []
        df = df.copy()
        df['rule_validation_status'] = 'PASSED'
        df['rule_violations'] = ''

        checks = [
            self._check_duplicate_transactions,
            self._check_amount_range,
            self._check_required_fields,
            self._check_currency_codes,
            self._check_negative_amounts,
        ]

        for check in checks:
            df, new_violations = check(df)
            violations.extend(new_violations)

        passed  = len(df[df['rule_validation_status'] == 'PASSED'])
        failed  = len(df[df['rule_validation_status'] == 'FAILED'])
        logger.info(f"Rule validation: {passed} passed, {failed} failed")
        return df, violations

    def _check_duplicate_transactions(self, df):
        violations = []
        dupes = df[df.duplicated('transaction_id', keep=False)]
        for idx in dupes.index:
            df.loc[idx, 'rule_validation_status'] = 'FAILED'
            df.loc[idx, 'rule_violations'] += 'DUPLICATE_TXN_ID|'
            violations.append({
                'transaction_id': df.loc[idx, 'transaction_id'],
                'rule': 'DUPLICATE_CHECK',
                'detail': 'Duplicate transaction_id found'
            })
        return df, violations

    def _check_amount_range(self, df):
        violations = []
        # Flag amounts above $500,000 as requiring manual review
        high_amount = df[df['amount'] > 500000]
        for idx in high_amount.index:
            df.loc[idx, 'rule_validation_status'] = 'REVIEW'
            violations.append({
                'transaction_id': df.loc[idx, 'transaction_id'],
                'rule': 'AMOUNT_RANGE',
                'detail': f"Amount ${df.loc[idx, 'amount']:,.2f} exceeds $500,000 threshold"
            })
        return df, violations

    def _check_required_fields(self, df):
        violations = []
        required = ['transaction_id', 'account_id', 'amount', 'transaction_date']
        for field in required:
            null_rows = df[df[field].isna()]
            for idx in null_rows.index:
                df.loc[idx, 'rule_validation_status'] = 'FAILED'
                violations.append({
                    'transaction_id': df.loc[idx, 'transaction_id'],
                    'rule': 'REQUIRED_FIELD',
                    'detail': f"Missing required field: {field}"
                })
        return df, violations

    def _check_currency_codes(self, df):
        violations = []
        valid_currencies = {'USD', 'EUR', 'GBP', 'CAD', 'JPY'}
        invalid = df[~df['currency'].isin(valid_currencies)]
        for idx in invalid.index:
            df.loc[idx, 'rule_validation_status'] = 'FAILED'
            violations.append({
                'transaction_id': df.loc[idx, 'transaction_id'],
                'rule': 'INVALID_CURRENCY',
                'detail': f"Unrecognized currency: {df.loc[idx, 'currency']}"
            })
        return df, violations

    def _check_negative_amounts(self, df):
        violations = []
        # Negative amounts are valid for refunds but need flagging
        neg = df[(df['amount'] < 0) & (df['merchant_category'] != 'REFUND')]
        for idx in neg.index:
            df.loc[idx, 'rule_validation_status'] = 'REVIEW'
            violations.append({
                'transaction_id': df.loc[idx, 'transaction_id'],
                'rule': 'NEGATIVE_AMOUNT',
                'detail': f"Negative amount ${df.loc[idx, 'amount']:,.2f} for non-refund transaction"
            })
        return df, violations
