"""
main.py
-------
Pipeline Orchestrator — ties all stages together.
This is the entry point that runs the full ETL pipeline.

Usage:
    python main.py

Environment variables required:
    ANTHROPIC_API_KEY=your-key-here
"""

import logging
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('pipeline.log')
    ]
)
logger = logging.getLogger(__name__)

# Import pipeline components
from pipeline.extractor        import DataExtractor
from pipeline.transformer      import DataTransformer
from pipeline.loader           import DataLoader
from validators.rule_validator import RuleValidator
from validators.ai_validator   import AIValidator
from reports.report_generator  import ReportGenerator


def run_pipeline(
    source_path:  str = "data/sample_transactions.csv",
    output_path:  str = "data/validated_output.csv",
    report_path:  str = "reports/quality_report.html",
):
    """
    Run the complete Intelligent ETL Pipeline.

    Stages:
        1. Extract  — load raw financial transaction data
        2. Transform — clean, standardize, add derived fields
        3. Rule Validate — traditional hardcoded checks
        4. AI Validate  — Claude AI contextual analysis ⭐
        5. Load     — write validated data to target
        6. Report   — generate HTML quality report
    """
    print("\n" + "="*60)
    print("  🤖 INTELLIGENT ETL PIPELINE WITH AI VALIDATION")
    print("="*60 + "\n")

    # ── STAGE 1: EXTRACT ──────────────────────────────────────
    print("📥 Stage 1: Extracting data...")
    extractor = DataExtractor(source_path)
    raw_df    = extractor.extract()
    print(f"   ✅ {len(raw_df):,} records loaded\n")

    # ── STAGE 2: TRANSFORM ────────────────────────────────────
    print("🔄 Stage 2: Transforming data...")
    transformer           = DataTransformer()
    transformed_df, t_issues = transformer.transform(raw_df)
    print(f"   ✅ {len(transformed_df):,} records transformed")
    print(f"   ⚠️  {len(t_issues)} transformation issues found\n")

    # ── STAGE 3: RULE-BASED VALIDATION ────────────────────────
    print("📋 Stage 3: Running rule-based validation...")
    rule_validator        = RuleValidator()
    validated_df, r_violations = rule_validator.validate(transformed_df)
    passed_rules = len(validated_df[validated_df['rule_validation_status'] == 'PASSED'])
    print(f"   ✅ {passed_rules:,} records passed rule validation")
    print(f"   ⚠️  {len(r_violations)} rule violations found\n")

    # ── STAGE 4: AI VALIDATION ────────────────────────────────
    print("🤖 Stage 4: Running AI validation (Claude)...")
    print("   Analyzing high-risk records for contextual anomalies...")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("   ⚠️  ANTHROPIC_API_KEY not set — skipping AI validation")
        print("   Set: export ANTHROPIC_API_KEY=your-key\n")
        validated_df['ai_validation_status'] = 'SKIPPED'
        validated_df['ai_explanation']       = 'API key not configured'
        validated_df['ai_suggested_action']  = 'REVIEW'
        validated_df['ai_confidence']        = 0.0
        ai_summary = "AI validation was skipped — API key not configured."
    else:
        ai_validator    = AIValidator(api_key)
        validated_df    = ai_validator.validate(validated_df)
        ai_summary      = ai_validator.analyze_data_quality(validated_df)

        ai_passed   = len(validated_df[validated_df['ai_validation_status'] == 'PASSED'])
        ai_flagged  = len(validated_df[validated_df['ai_validation_status'] == 'FLAGGED'])
        print(f"   ✅ {ai_passed:,} records passed AI validation")
        print(f"   🚨 {ai_flagged:,} records flagged by AI with explanations\n")

    # ── STAGE 5: LOAD ─────────────────────────────────────────
    print("💾 Stage 5: Loading validated data...")
    loader      = DataLoader(output_path)
    load_stats  = loader.load(validated_df)
    print(f"   ✅ {load_stats['loaded_records']:,} clean records loaded")
    print(f"   🔒 {load_stats['quarantined']:,} records quarantined for review\n")

    # ── STAGE 6: REPORT ───────────────────────────────────────
    print("📊 Stage 6: Generating quality report...")
    reporter = ReportGenerator()
    reporter.generate(
        df            = validated_df,
        ai_summary    = ai_summary,
        rule_violations = r_violations,
        load_stats    = load_stats,
        output_path   = report_path
    )
    print(f"   ✅ Report saved to: {report_path}\n")

    # ── SUMMARY ───────────────────────────────────────────────
    print("="*60)
    print("  ✅ PIPELINE COMPLETE")
    print("="*60)
    print(f"  Total records processed : {len(raw_df):,}")
    print(f"  Records loaded (clean)  : {load_stats['loaded_records']:,}")
    print(f"  Records quarantined     : {load_stats['quarantined']:,}")
    print(f"  Rule violations         : {len(r_violations)}")
    print(f"  AI flagged              : {len(validated_df[validated_df['ai_validation_status'] == 'FLAGGED']):,}")
    print(f"  Quality report          : {report_path}")
    print("="*60 + "\n")

    return validated_df, load_stats


if __name__ == "__main__":
    run_pipeline()
