# Zippto Night Owl Analytics (AccioJob India AI Open — Round 2)

End-to-end pipeline, SQL queries, A/B test evaluation, demand forecast, CFO memo, and Streamlit dashboard for Zippto's midnight-to-4 AM delivery launch (00:00–04:00 IST, since 28 September 2026).

## Quick Start
1. Unzip `zippto_night_owl_v1.1.zip` into `data/raw/`.
2. Install packages: `pip install -r requirements.txt`
3. Clean data & build SQLite DB: `python src/data_pipeline.py`
4. Run dashboard: `streamlit run app.py`
