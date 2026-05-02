# 🤖 Intelligent ETL Pipeline with AI Validation Layer

A production-grade ETL pipeline that uses **Claude AI (Anthropic)** to intelligently validate, 
detect anomalies, and explain data quality issues in financial transaction data — going far beyond 
traditional rule-based validation.

## 🎯 What Makes This Different

Traditional data pipelines use hardcoded rules: `if value > 1000000: flag_error`. 

This pipeline uses **Claude AI** to:
- Detect **contextually unusual** records that rules would miss
- Generate **human-readable explanations** of data quality issues
- Suggest **automated fixes** for common data problems
- Produce **intelligent reconciliation reports**

## 🏗️ Architecture

```
Raw CSV Data
     │
     ▼
┌─────────────┐
│   Extract   │  → Load raw financial transactions
└─────────────┘
     │
     ▼
┌─────────────┐
│  Transform  │  → Clean, standardize, enrich data
└─────────────┘
     │
     ▼
┌──────────────────────────┐
│  AI Validation Layer     │  ← Claude AI analyzes data quality
│  (Claude Anthropic API)  │  ← Detects anomalies + explains them
└──────────────────────────┘
     │
     ▼
┌─────────────┐
│    Load     │  → Write validated data to target
└─────────────┘
     │
     ▼
┌─────────────┐
│   Report    │  → HTML quality report with AI insights
└─────────────┘
```

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/mmehta24/intelligent-etl-pipeline
cd intelligent-etl-pipeline
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set your Anthropic API key
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

### 4. Run the pipeline
```bash
python main.py
```

### 5. View the quality report
```
Open reports/quality_report.html in your browser
```

## 📁 Project Structure

```
intelligent-etl-pipeline/
├── main.py                          # Pipeline orchestrator
├── requirements.txt
├── pipeline/
│   ├── extractor.py                 # Extract: load raw data
│   ├── transformer.py               # Transform: clean & enrich
│   └── loader.py                    # Load: write validated data
├── validators/
│   ├── rule_validator.py            # Traditional rule-based checks
│   └── ai_validator.py              # Claude AI validation layer ⭐
├── reports/
│   └── report_generator.py          # HTML quality report
├── tests/
│   ├── test_transformer.py
│   └── test_validators.py
└── data/
    ├── sample_transactions.csv      # Sample input data
    └── validated_output.csv         # Pipeline output
```

## 🤖 AI Validation Features

### Anomaly Detection
Claude analyzes batches of transactions and identifies:
- Unusually large amounts relative to account history
- Suspicious timing patterns (3 AM transactions)
- Geographic inconsistencies
- Merchant category mismatches

### Intelligent Explanations
Instead of `ERROR: amount > threshold`, you get:
> *"Transaction #1042 shows a $47,000 wire transfer at 3:17 AM to an overseas account from a retail customer whose average transaction is $85. This pattern is consistent with account takeover fraud."*

### Automated Fix Suggestions
Claude suggests:
- How to handle NULL values based on context
- Whether outliers should be flagged or corrected
- Data type conversion recommendations

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.9+ |
| AI Layer | Anthropic Claude API |
| Data Processing | Pandas |
| Validation | Custom + AI |
| Reporting | HTML/CSS |
| Testing | pytest |
| Config | python-dotenv |

## 📊 Sample Output

```
🚀 Starting Intelligent ETL Pipeline...
📥 Extracting data... 1,000 records loaded
🔄 Transforming data... 987 records passed transformation
🤖 Running AI validation... (Claude analyzing 987 records)
   ✅ 961 records passed AI validation
   ⚠️  26 records flagged with AI insights
📊 Generating quality report...
✅ Pipeline complete! Report saved to reports/quality_report.html
```

## 💼 Interview Talking Points

This project demonstrates:
1. **AI integration** — using LLMs to augment traditional validation rules
2. **Production pipeline patterns** — extract, transform, validate, load
3. **Data quality discipline** — multiple validation layers
4. **Engineering best practices** — modular code, unit tests, documentation
5. **Real-world applicability** — financial domain with regulatory awareness

## 🔗 Related Projects

- [SQL Analytics Library](https://github.com/mmehta24/sql-analytics-library)
- [Data Quality Framework](https://github.com/mmehta24/data-quality-framework)
- [dbt Warehouse Design](https://github.com/mmehta24/dbt-warehouse-design)

---
*Built by Mitalkumar Mehta — Senior Data Engineer*  
*LinkedIn: linkedin.com/in/mmehta24*
