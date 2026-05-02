"""
report_generator.py
-------------------
Generates a beautiful HTML quality report with AI insights.
This is what you show in interviews — a real, visual output.
"""

import pandas as pd
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generates HTML data quality report with AI insights."""

    def generate(self, df: pd.DataFrame, ai_summary: str,
                 rule_violations: list, load_stats: dict,
                 output_path: str) -> str:
        """Generate and save HTML quality report."""

        flagged   = df[df['ai_validation_status'] == 'FLAGGED']
        passed    = df[df['ai_validation_status'] == 'PASSED']
        pass_rate = round(len(passed) / len(df) * 100, 1) if len(df) > 0 else 0

        flagged_rows = ""
        for _, row in flagged.iterrows():
            flagged_rows += f"""
            <tr>
                <td><code>{row.get('transaction_id','')}</code></td>
                <td>${float(row['amount']):,.2f}" if pd.notna(row['amount']) else 'N/A'</td>
                <td>{row.get('merchant_name','')}</td>
                <td>{row.get('country','')}</td>
                <td class="explanation">{row.get('ai_explanation','')}</td>
                <td><span class="badge badge-action">{row.get('ai_suggested_action','')}</span></td>
            </tr>"""

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ETL Pipeline Quality Report</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', sans-serif; background: #0f1117; color: #e2e8f0; padding: 2rem; }}
  .header {{ background: linear-gradient(135deg, #1a1f2e, #2d3748); border-radius: 12px; padding: 2rem; margin-bottom: 2rem; border-left: 4px solid #4299e1; }}
  .header h1 {{ font-size: 1.8rem; color: #63b3ed; margin-bottom: 0.5rem; }}
  .header p {{ color: #a0aec0; font-size: 0.9rem; }}
  .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
  .stat-card {{ background: #1a1f2e; border-radius: 10px; padding: 1.25rem; text-align: center; border: 1px solid #2d3748; }}
  .stat-value {{ font-size: 2rem; font-weight: 700; margin-bottom: 0.25rem; }}
  .stat-label {{ font-size: 0.8rem; color: #718096; text-transform: uppercase; letter-spacing: 0.05em; }}
  .green {{ color: #68d391; }} .red {{ color: #fc8181; }} .yellow {{ color: #f6e05e; }} .blue {{ color: #63b3ed; }}
  .ai-section {{ background: #1a1f2e; border-radius: 10px; padding: 1.5rem; margin-bottom: 2rem; border: 1px solid #4299e1; }}
  .ai-section h2 {{ color: #63b3ed; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem; }}
  .ai-summary {{ background: #2d3748; border-radius: 8px; padding: 1rem; line-height: 1.7; color: #cbd5e0; font-style: italic; }}
  .table-section {{ background: #1a1f2e; border-radius: 10px; padding: 1.5rem; margin-bottom: 2rem; border: 1px solid #2d3748; }}
  .table-section h2 {{ color: #fc8181; margin-bottom: 1rem; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
  th {{ background: #2d3748; color: #a0aec0; padding: 0.75rem; text-align: left; text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.05em; }}
  td {{ padding: 0.75rem; border-bottom: 1px solid #2d3748; vertical-align: top; }}
  tr:hover {{ background: #2d3748; }}
  .explanation {{ max-width: 300px; color: #a0aec0; font-size: 0.8rem; line-height: 1.5; }}
  code {{ background: #2d3748; padding: 0.1rem 0.4rem; border-radius: 4px; font-size: 0.8rem; color: #63b3ed; }}
  .badge-action {{ background: #744210; color: #f6e05e; padding: 0.2rem 0.6rem; border-radius: 20px; font-size: 0.7rem; font-weight: 600; white-space: nowrap; }}
  .footer {{ text-align: center; color: #4a5568; font-size: 0.8rem; margin-top: 2rem; }}
</style>
</head>
<body>

<div class="header">
  <h1>🤖 Intelligent ETL Pipeline — Quality Report</h1>
  <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} &nbsp;|&nbsp; 
     Pipeline Version: 1.0.0 &nbsp;|&nbsp;
     AI Model: Claude Sonnet</p>
</div>

<div class="stats-grid">
  <div class="stat-card">
    <div class="stat-value blue">{len(df):,}</div>
    <div class="stat-label">Total Records</div>
  </div>
  <div class="stat-card">
    <div class="stat-value green">{len(passed):,}</div>
    <div class="stat-label">AI Passed</div>
  </div>
  <div class="stat-card">
    <div class="stat-value red">{len(flagged):,}</div>
    <div class="stat-label">AI Flagged</div>
  </div>
  <div class="stat-card">
    <div class="stat-value {'green' if pass_rate >= 90 else 'yellow'}">{pass_rate}%</div>
    <div class="stat-label">Pass Rate</div>
  </div>
  <div class="stat-card">
    <div class="stat-value yellow">{len(rule_violations):,}</div>
    <div class="stat-label">Rule Violations</div>
  </div>
  <div class="stat-card">
    <div class="stat-value green">{load_stats.get('loaded_records', 0):,}</div>
    <div class="stat-label">Records Loaded</div>
  </div>
</div>

<div class="ai-section">
  <h2>🤖 AI Data Quality Summary (Claude)</h2>
  <div class="ai-summary">{ai_summary}</div>
</div>

<div class="table-section">
  <h2>⚠️ AI Flagged Records ({len(flagged)} records)</h2>
  {'<p style="color:#a0aec0;">No records flagged by AI. All transactions passed validation.</p>' if len(flagged) == 0 else f'''
  <table>
    <thead>
      <tr>
        <th>Transaction ID</th><th>Amount</th><th>Merchant</th>
        <th>Country</th><th>AI Explanation</th><th>Action</th>
      </tr>
    </thead>
    <tbody>{flagged_rows}</tbody>
  </table>'''}
</div>

<div class="footer">
  <p>Intelligent ETL Pipeline with AI Validation Layer &nbsp;|&nbsp; 
     Built by Mitalkumar Mehta &nbsp;|&nbsp; 
     linkedin.com/in/mmehta24</p>
</div>

</body>
</html>"""

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            f.write(html)

        logger.info(f"Quality report saved to {output_path}")
        return output_path
