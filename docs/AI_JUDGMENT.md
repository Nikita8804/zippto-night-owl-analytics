# M7: AI Judgment Log
- **Where AI helped:** Scaffolding the ETL pipeline, SQLite export, A/B test helpers, and Streamlit layout.
- **How I verified it:** Cross-checked `audit_log.json` counts and SQL outputs against pandas aggregations.
- **One place AI was wrong:** Initial margin formula assumed `GMV - refund - discount` instead of `0.22 * (GMV - discount) + delivery_fee` from `cost_sheet.json`.
