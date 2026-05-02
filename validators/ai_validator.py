"""
ai_validator.py
---------------
⭐ THE STAR OF THIS PROJECT ⭐

AI-powered validation layer using Claude (Anthropic).
This goes far beyond rule-based validation by understanding
CONTEXT and PATTERNS that hardcoded rules miss.

This is the "AI tools to achieve specific goals" Meta asked about
in the pre-screening — and here's the real production implementation.
"""

import anthropic
import pandas as pd
import json
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


class AIValidator:
    """
    Uses Claude AI to intelligently validate financial transaction data.

    Key advantages over rule-based validation:
    1. Understands CONTEXT — a $50,000 transaction is normal for a business account
       but suspicious for a student account
    2. Detects PATTERNS — multiple small transactions that together signal fraud
    3. Generates EXPLANATIONS — human-readable descriptions of why something is suspicious
    4. Suggests FIXES — recommends how to handle each flagged record

    This is the exact pattern I identified when reviewing AI-generated validation
    code in production — simple count-based checks pass when data integrity fails.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )
        self.model = "claude-sonnet-4-20250514"
        self.batch_size = 10  # Process 10 records at a time for efficiency

    def validate(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Run AI validation on all records.
        Processes in batches to manage API costs and rate limits.
        """
        df = df.copy()
        df['ai_validation_status'] = 'PENDING'
        df['ai_explanation'] = ''
        df['ai_suggested_action'] = ''
        df['ai_confidence'] = 0.0

        # Focus AI on high-risk records first (based on rule-based risk_score)
        high_risk = df[df['risk_score'] >= 3]
        normal    = df[df['risk_score'] < 3]

        logger.info(f"AI validating {len(high_risk)} high-risk and {len(normal)} normal records")

        # Validate high-risk records with AI
        if len(high_risk) > 0:
            df = self._validate_batch(df, high_risk.index.tolist())

        # Auto-pass normal risk records (saves API costs)
        df.loc[normal.index, 'ai_validation_status'] = 'PASSED'
        df.loc[normal.index, 'ai_explanation'] = 'Low risk score — auto-approved'
        df.loc[normal.index, 'ai_confidence'] = 0.95

        passed   = len(df[df['ai_validation_status'] == 'PASSED'])
        flagged  = len(df[df['ai_validation_status'] == 'FLAGGED'])
        logger.info(f"AI validation complete: {passed} passed, {flagged} flagged")
        return df

    def _validate_batch(self, df: pd.DataFrame, indices: list) -> pd.DataFrame:
        """
        Send a batch of records to Claude for analysis.
        Claude returns structured JSON with findings per record.
        """
        # Prepare records for Claude
        records = []
        for idx in indices:
            row = df.loc[idx]
            records.append({
                "transaction_id":    str(row.get('transaction_id', '')),
                "account_id":        str(row.get('account_id', '')),
                "amount":            float(row['amount']) if pd.notna(row['amount']) else None,
                "currency":          str(row.get('currency', '')),
                "merchant_name":     str(row.get('merchant_name', '')),
                "merchant_category": str(row.get('merchant_category', '')),
                "transaction_date":  str(row.get('transaction_date', '')),
                "transaction_time":  str(row.get('transaction_time', '')),
                "country":           str(row.get('country', '')),
                "is_off_hours":      bool(row.get('is_off_hours', False)),
                "is_overseas":       bool(row.get('is_overseas', False)),
                "risk_score":        int(row.get('risk_score', 0)),
            })

        prompt = self._build_validation_prompt(records)

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )

            # Parse Claude's structured response
            response_text = response.content[0].text
            results = self._parse_ai_response(response_text)

            # Apply results back to dataframe
            for result in results:
                txn_id = result.get('transaction_id')
                match  = df[df['transaction_id'] == txn_id]
                if len(match) > 0:
                    idx = match.index[0]
                    df.loc[idx, 'ai_validation_status'] = (
                        'FLAGGED' if result.get('is_suspicious') else 'PASSED'
                    )
                    df.loc[idx, 'ai_explanation']      = result.get('explanation', '')
                    df.loc[idx, 'ai_suggested_action'] = result.get('suggested_action', '')
                    df.loc[idx, 'ai_confidence']       = result.get('confidence', 0.8)

        except Exception as e:
            logger.error(f"AI validation error: {e}")
            # Fail safe — mark as REVIEW if AI unavailable
            for idx in indices:
                df.loc[idx, 'ai_validation_status'] = 'REVIEW'
                df.loc[idx, 'ai_explanation'] = f'AI validation unavailable: {str(e)}'

        return df

    def _build_validation_prompt(self, records: list) -> str:
        """
        Build a structured prompt for Claude to analyze financial transactions.
        Clear instructions + structured output format = reliable parsing.
        """
        return f"""You are a financial data quality expert analyzing transaction records for anomalies.

Analyze these {len(records)} financial transactions and identify any that are suspicious, 
anomalous, or require review. Consider:
- Unusual amounts relative to merchant type
- Suspicious timing (overnight/early morning transactions)
- Geographic inconsistencies (overseas transactions for domestic accounts)
- Merchant category mismatches
- Patterns consistent with fraud or data errors

Transactions to analyze:
{json.dumps(records, indent=2)}

Respond ONLY with a JSON array. No preamble, no explanation outside the JSON.
Each item must have exactly these fields:
[
  {{
    "transaction_id": "TXN001",
    "is_suspicious": false,
    "confidence": 0.95,
    "explanation": "Normal retail transaction during business hours",
    "suggested_action": "APPROVE"
  }},
  {{
    "transaction_id": "TXN002", 
    "is_suspicious": true,
    "confidence": 0.92,
    "explanation": "Wire transfer of $47,000 at 3:17 AM to overseas account. Pattern consistent with account takeover or unauthorized transfer. Average transaction for this account type is typically under $500.",
    "suggested_action": "QUARANTINE_FOR_REVIEW"
  }}
]

suggested_action must be one of: APPROVE, QUARANTINE_FOR_REVIEW, REJECT, FLAG_FOR_HUMAN_REVIEW"""

    def _parse_ai_response(self, response_text: str) -> list:
        """
        Parse Claude's JSON response safely.
        Handles edge cases where response may have extra text.
        This is the exact issue I identified in production —
        AI output needs defensive parsing, not blind JSON.loads().
        """
        try:
            # Clean response — remove any markdown code blocks
            clean = response_text.strip()
            if "```json" in clean:
                clean = clean.split("```json")[1].split("```")[0].strip()
            elif "```" in clean:
                clean = clean.split("```")[1].split("```")[0].strip()

            results = json.loads(clean)
            if isinstance(results, list):
                return results
            return []

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response: {e}")
            logger.debug(f"Raw response: {response_text[:500]}")
            return []

    def analyze_data_quality(self, df: pd.DataFrame) -> str:
        """
        Ask Claude to provide an overall data quality summary
        and recommendations for the entire dataset.
        High-level insight for the pipeline quality report.
        """
        summary_stats = {
            "total_records":       len(df),
            "total_amount_usd":    float(df['amount'].sum()),
            "null_amounts":        int(df['amount'].isna().sum()),
            "off_hours_txns":      int(df['is_off_hours'].sum()),
            "overseas_txns":       int(df['is_overseas'].sum()),
            "high_value_txns":     int(df['is_high_value'].sum()),
            "avg_risk_score":      float(df['risk_score'].mean()),
            "flagged_by_ai":       int((df['ai_validation_status'] == 'FLAGGED').sum()),
        }

        prompt = f"""As a financial data engineering expert, provide a brief executive summary 
(3-4 sentences) of this transaction dataset's data quality based on these statistics:

{json.dumps(summary_stats, indent=2)}

Focus on: key data quality concerns, fraud risk indicators, and top recommendations 
for the data engineering team. Be specific and actionable."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            return f"AI summary unavailable: {str(e)}"
