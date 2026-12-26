# Zippto Night Owl Analytics — Executive Report & Technical Audit
**Event:** AccioJob India AI Open — Round 2 (Data Analyst · Gen AI)  
**Author:** Nikita Tembhurne  
**Repository:** `https://github.com/Nikita8804/zippto-night-owl-analytics`  
**Live Dashboard:** Deployed on Streamlit Community Cloud (`app.py`)  
**Report Date:** December 27, 2026  

---

## 1. Executive Summary & CFO Verdict

This report evaluates **Zippto Night Owl**, the 00:00–04:00 IST late-night delivery launch (launch period: $\ge$ 28 Sep 2026) across four metropolitan markets: **Bengaluru, Mumbai, Gurugram, and Hyderabad**.

### Launch-Window Headline KPIs (Cleaned Delivered Orders)
| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Launch Orders** | **52,253** | Cleaned delivered orders since 28 Sep 2026 |
| **Net GMV** | **₹29,166,617** | Post-refund net gross merchandise value |
| **Average Order Value (AOV)** | **₹558** | Mean order value in launch window |
| **Contribution Margin / Order** | **₹88.93** | Positive before optional store-night fixed cost overrides |
| **Night Repeat Rate** | **39.5%** | Share of night customers placing $\ge 2$ night orders |
| **On-Time %** | **N/A** | Pending column mapping verification in raw schema |

### Core Recommendation
* **Scale Selectively, Guard Fixed Store-Night Costs:** Night orders show healthy repeat behavior (**39.5%**) and positive variable contribution margin (**₹88.93 / order**) across all four cities. However, CFO sign-off for permanent 00:00–04:00 IST expansion should depend on **store-night fixed cost coverage** (default assumption: ₹2,300 per store-night), which can be stress-tested dynamically in the dashboard's **Store-night cost assumptions (Q6 / Q7)** panel.
* **Operational Priority:** Verify the promised vs. delivered timestamp columns in the raw dataset to populate the **On-Time %** SLA metric before expanding to lower-density zones.

---

## 2. Data Cleaning & Pipeline Audit

All data cleaning is executed reproducibly via `src/data_pipeline.py`, producing `data/processed/orders_clean.csv` (58.17 MB) and `data/processed/audit_log.json`.

### City Name Standardization (Fixed Duplicate Split)
During visual verification of the Contribution Margin chart, duplicate city labels were caught and resolved (`Bombay` $\rightarrow$ `Mumbai`, `Gurgaon` $\rightarrow$ `Gurugram`). Re-running the pipeline successfully consolidated the **316,981** cleaned 16-week delivered orders into exactly **4 launch cities**:

| Clean City Name | Total Clean Orders (16w) | Share of Total |
| :--- | ---: | ---: |
| **Bengaluru** | 107,135 | 33.80% |
| **Mumbai** | 97,030 | 30.61% |
| **Gurugram** | 56,772 | 17.91% |
| **Hyderabad** | 56,044 | 17.68% |
| **Total** | **316,981** | **100.00%** |

*Zero unmapped duplicates (`Bombay`, `Gurgaon`) remain in `orders_clean.csv`.*

### Reproducible Pipeline Controls
* **Raw Data Protection:** `data/raw/` is excluded from version control via `.gitignore`.
* **Local Database Exclusion:** `data/processed/zippto.db` (57 MB) is ignored to keep the GitHub repository lean while keeping `orders_clean.csv` and `audit_log.json` tracked for Streamlit Cloud deployment.
* **Caching:** Dashboard loads data using `@st.cache_data` in `app.py` for responsive filtering across City, Window, Week, and Experiment arms.

---

## 3. Unit Economics & Dashboard Architecture

The **Zippto Night Owl — CFO vs. Growth Cockpit** (`app.py`) uses a high-contrast dark bento UI built with Streamlit and Plotly, organized into **7 interactive tabs**:

1. **Verdict & Bento:** 6-KPI bento strip, hourly order volume area chart (highlighting the 00:00–04:00 IST night launch window), and horizontal Contribution Margin / Order bar chart by city.
2. **Unit Economics:** City $\times$ Time Window breakdown of orders, Net GMV, AOV, and CM/order.
3. **Experiment:** Sample ratio checks, Welch t-test lift metrics, and weekly night orders per assigned user (novelty check).
4. **12 Questions:** Automated SQL/pandas audit summary table mapping each evaluation question to its query logic.
5. **Ask the Data:** Natural-language prompt box for quick lookups (`worst city`, `night share`, `repeat rate`, `utc`).
6. **Forecast & Halo:** 4-week night demand forecast and day-order halo effect analysis.
7. **Audit & AI Log:** Raw `audit_log.json` viewer and embedded `docs/AI_JUDGMENT.md`.

---

## 4. 12-Question Verification Matrix

| # | Question | Source / Calculation |
| :--- | :--- | :--- |
| **Q1** | Delivered orders (16w) | `316,981` cleaned orders (`orders_clean.csv`) |
| **Q2** | Net GMV by city (ranked) | `GROUP BY city_clean ORDER BY net_gmv DESC` |
| **Q3** | Night share (%) | `AVG(is_night) * 100` (see live app **12 Questions** tab) |
| **Q4** | AOV Night vs Day | `AVG(gmv) GROUP BY time_window` |
| **Q5** | On-time % | `AVG(delivered_mins <= promised_mins)` (currently `N/A` pending column check) |
| **Q6** | CM / order Night vs Day | Computed via `cost_sheet.json` formula + store-night override |
| **Q7** | Worst night CM city | `MIN(CM) WHERE is_night = 1` |
| **Q8** | Night repeat rate | **39.5%** (customers with $\ge 2$ night orders) |
| **Q9** | Refund rate (% GMV) | `SUM(refund) / SUM(gmv) * 100` |
| **Q10** | Duplicates removed | Logged in `data/processed/audit_log.json` |
| **Q11** | Raw UTC rows | Logged in `data/processed/audit_log.json` |
| **Q12** | Experiment lift | Welch t-test on `night_orders / user` (see **Experiment** tab) |

---

## 5. AI Judgment Log (Human-in-the-Loop Verification)

Throughout development, AI assistance was audited and corrected using direct data checks rather than blindly accepted:

1. **Caught Unmerged Cities in `CITY_MAP`:** The initial AI-generated `CITY_MAP` included a typo (`"mumbay"`) instead of `"bombay"` and omitted `"gurgaon"` $\rightarrow$ `"Gurugram"`. Visual inspection of the dashboard chart caught the 6-city split; updating `CITY_MAP`, re-running `src/data_pipeline.py`, and verifying via `df['city_clean'].value_counts()` confirmed the exact 4-city dataset.
2. **Prevented Stale-Cache False Positives:** After rebuilding `orders_clean.csv`, the browser initially displayed the old 6-city chart. Clearing Streamlit's `@st.cache_data` cache and restarting the app resolved the discrepancy.
3. **Caught Dark-Theme Chart Contrast Issues:** Plotly chart backgrounds defaulted to white inside the dark bento cards, and chart titles/legends blended into `#111927`. Explicitly styling `paper_bgcolor`, `plot_bgcolor`, `title.font.color`, `legend.font.color`, and axis fonts via `style_fig()` fixed readability across all charts.
4. **Managed GitHub File-Size Limits:** Identified `data/processed/zippto.db` (57 MB) as redundant for cloud deployment and excluded it via `.gitignore` while keeping `orders_clean.csv` (58.17 MB) under GitHub's 100 MB hard limit.

---

## 6. Deployment & Submission Checklist

* **GitHub Repository:** `https://github.com/Nikita8804/zippto-night-owl-analytics` (Public, `main` branch)
* **Live Dashboard:** Streamlit Community Cloud (`app.py`, no login required)
* **Report Sharing:** Upload this document to Google Docs (or Notion / export to PDF) and set access to **Anyone with the link can view**.