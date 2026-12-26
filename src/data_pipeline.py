import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

CITY_MAP = {
    "blr": "Bengaluru", "bengaluru": "Bengaluru", "bangalore": "Bengaluru",
    "bom": "Mumbai", "mumbai": "Mumbai", "mumbay": "Mumbai", "bombay": "Mumbai",
    "del": "Delhi", "delhi": "Delhi", "new delhi": "Delhi", "ncr": "Delhi",
    "ggn": "Gurugram", "gurgaon": "Gurugram", "gurugram": "Gurugram",
    "pnq": "Pune", "pune": "Pune", "poona": "Pune",
    "hyd": "Hyderabad", "hyderabad": "Hyderabad",
}

LAUNCH_DATE_IST = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")


def normalize_city(val):
    if pd.isna(val):
        return "Unknown"
    s = str(val).strip().lower()
    return CITY_MAP.get(s, str(val).strip().title())


def run_pipeline():
    audit = {}

    orders = pd.read_csv(RAW_DIR / "orders.csv")
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    riders = pd.read_csv(RAW_DIR / "riders.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
    rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    with open(RAW_DIR / "cost_sheet.json", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    audit["raw_total_rows"] = int(len(orders))
    audit["cost_sheet"] = cost_sheet

    df = orders.copy()
    for tbl in [df, customers, stores, riders, exp, rider_cost]:
        tbl.columns = [c.strip().lower().replace(" ", "_") for c in tbl.columns]
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    ts_col = next(
        (c for c in ["order_ts", "created_at", "order_timestamp", "timestamp", "placed_at"] if c in df.columns),
        None,
    )
    if ts_col is None:
        raise KeyError("Could not find timestamp column in orders.csv")

    if "source_system" in df.columns:
        is_utc = df["source_system"].astype(str).str.contains("utc", case=False, na=False)
    else:
        is_utc = df[ts_col].astype(str).str.contains(r"Z|UTC|\+00", case=False, na=False)
    audit["raw_utc_rows"] = int(is_utc.sum())

    ts_series = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns, Asia/Kolkata]")
    if is_utc.any():
        utc_parsed = pd.to_datetime(df.loc[is_utc, ts_col], errors="coerce", utc=True)
        ts_series.loc[is_utc] = utc_parsed.dt.tz_convert("Asia/Kolkata")
    if (~is_utc).any():
        ist_parsed = pd.to_datetime(df.loc[~is_utc, ts_col], errors="coerce")
        if ist_parsed.dt.tz is None:
            ist_parsed = ist_parsed.dt.tz_localize("Asia/Kolkata", ambiguous="NaT", nonexistent="shift_forward")
        else:
            ist_parsed = ist_parsed.dt.tz_convert("Asia/Kolkata")
        ts_series.loc[~is_utc] = ist_parsed
    df["order_ts_ist"] = ts_series

    if "city" in df.columns:
        audit["city_spelling_before"] = sorted(df["city"].dropna().astype(str).unique().tolist())
        df["city_clean"] = df["city"].apply(normalize_city)
        audit["city_spelling_after"] = sorted(df["city_clean"].dropna().unique().tolist())

    test_mask = pd.Series(False, index=df.index)
    if "is_test" in df.columns:
        test_mask |= df["is_test"].fillna(False).astype(bool)
    if "customer_id" in df.columns:
        test_mask |= df["customer_id"].astype(str).str.contains("test|qa|demo", case=False, na=False)
    if "status" in df.columns:
        test_mask |= df["status"].astype(str).str.contains("test", case=False, na=False)
    audit["test_orders_removed"] = int(test_mask.sum())
    df = df[~test_mask].copy()

    gmv_col = next((c for c in ["gmv", "order_value", "gross_amount", "amount"] if c in df.columns), "gmv")
    df[gmv_col] = pd.to_numeric(df[gmv_col], errors="coerce").fillna(0.0)
    is_refund = (df["status"].astype(str).str.upper().str.strip() == "REFUNDED") | (df[gmv_col] < 0)
    audit["refund_rows_separated"] = int(is_refund.sum())
    refunds = df[is_refund].copy()
    orders_pos = df[~is_refund].copy()

    before_dedup = len(orders_pos)
    id_col = "order_id" if "order_id" in orders_pos.columns else orders_pos.columns[0]
    orders_pos = orders_pos.drop_duplicates(subset=[id_col], keep="first")
    audit["duplicate_rows_removed"] = int(before_dedup - len(orders_pos))

    if not refunds.empty and id_col in refunds.columns:
        ref_agg = refunds.groupby(id_col)[gmv_col].sum().abs().rename("refund_amount")
        orders_pos = orders_pos.merge(ref_agg, on=id_col, how="left")
        orders_pos["refund_amount"] = orders_pos["refund_amount"].fillna(0.0)
    else:
        orders_pos["refund_amount"] = 0.0

    delivered_mask = orders_pos["status"].astype(str).str.lower().str.strip() == "delivered"
    audit["non_delivered_removed"] = int((~delivered_mask).sum())
    df_clean = orders_pos[delivered_mask].copy()

    if "customer_id" in df_clean.columns and "customer_id" in exp.columns:
        df_clean = df_clean.merge(exp, on="customer_id", how="left")

    df_clean["hour_ist"] = df_clean["order_ts_ist"].dt.hour
    df_clean["is_night"] = df_clean["hour_ist"].between(0, 3)
    df_clean["time_window"] = np.where(df_clean["is_night"], "Night (00-04 IST)", "Day (04-24 IST)")
    df_clean["since_launch"] = df_clean["order_ts_ist"] >= LAUNCH_DATE_IST
    df_clean["order_date"] = df_clean["order_ts_ist"].dt.date
    df_clean["week_start"] = df_clean["order_ts_ist"].dt.to_period("W").dt.start_time.dt.date

    if "delivered_mins" in df_clean.columns and "promised_mins" in df_clean.columns:
        df_clean["on_time"] = (df_clean["delivered_mins"] <= df_clean["promised_mins"]).astype(int)

    # Join rider cost by hour if present
    hour_col = next((c for c in ["hour", "hour_ist"] if c in rider_cost.columns), None)
    cost_col = next((c for c in ["rider_cost_per_order", "cost_per_order", "rider_cost"] if c in rider_cost.columns), None)
    if hour_col and cost_col and "rider_cost" not in df_clean.columns:
        rc = rider_cost[[hour_col, cost_col]].drop_duplicates().rename(columns={hour_col: "hour_ist", cost_col: "rider_cost"})
        df_clean = df_clean.merge(rc, on="hour_ist", how="left")

    audit["clean_delivered_orders_all_16w"] = int(len(df_clean))
    audit["clean_delivered_since_launch"] = int(df_clean["since_launch"].sum())

    df_clean.to_csv(PROCESSED_DIR / "orders_clean.csv", index=False)
    conn = sqlite3.connect(PROCESSED_DIR / "zippto.db")
    df_clean.to_sql("orders_clean", conn, if_exists="replace", index=False)
    customers.to_sql("customers", conn, if_exists="replace", index=False)
    stores.to_sql("stores", conn, if_exists="replace", index=False)
    riders.to_sql("riders", conn, if_exists="replace", index=False)
    exp.to_sql("experiment_assignment", conn, if_exists="replace", index=False)
    rider_cost.to_sql("cost_rider_by_hour", conn, if_exists="replace", index=False)
    conn.close()

    with open(PROCESSED_DIR / "audit_log.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    print("Pipeline complete! Audit Summary:")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    run_pipeline()
