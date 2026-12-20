# Eswatini Election Reporting Dashboard

A data validation and reporting dashboard built with Python, `pandas`, and `Streamlit` for Eswatini's non-partisan Tinkhundla electoral system (59 constituencies across Manzini, Hhohho, Shiselweni, and Lubombo).

> **Note:** The included `data/sample_results.csv` file contains synthetic placeholder data with deliberate data-quality errors to demonstrate automated validation.

## Features
- **Automated Data Validation (`validation.py`):** Normalizes headers, checks constituency names against `data/constituencies_ref.csv`, flags missing/non-numeric votes, over-voting, invalid stages, region mismatches, and duplicate entries—while preserving legitimate `0`-vote rows.
- **Stage-Separated Metrics (`metrics.py`):** Computes turnout %, vote shares, regional totals, and constituency winners separately for `Primary` and `Secondary` stages to prevent double-counting.
- **Interactive Dashboard (`app.py`):** Supports custom CSV uploads, region filters, regional bar charts, searchable winners table, and a downloadable Data Quality Audit report.

## Project Structure
```text
├── app.py                     # Streamlit dashboard UI
├── validation.py              # CSV ingestion & validation engine
├── metrics.py                 # Stage-separated aggregations & winners
├── requirements.txt           # Cloud deployment dependencies
└── data/
    ├── constituencies_ref.csv # Official 59-constituency lookup
    └── sample_results.csv     # Synthetic test fixture with injected errors
