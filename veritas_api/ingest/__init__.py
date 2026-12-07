"""
veritas_api.ingest
==================
Ingestion pipelines for Veritas.
- Screener.in CSV import
- yfinance background batch ingestion

Strict Policy:
- No scraping.
- Never fetch financial data while a user request waits.
- External source outages must not corrupt or erase existing data.
"""
