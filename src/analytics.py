import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

PROCESSED_DIR = Path("data/processed")


def load_data():
    df = pd.read_csv(PROCESSED_DIR / "orders_clean.csv")
    with open(PROCESSED_DIR / "audit_log.json", encoding="utf-8") as f:
        audit = json.load(f)
    return df, audit


def get_col(df, candidates, default=0.0):
    for c in candidates:
        if c in df.columns:
            return pd.to_numeric(df[c], errors="coerce").fillna(default)
    return pd.Series(default, index=df.index)


def compute_unit_economics(df, gross_margin=0.22, packaging_cost=7.0, night_store_cost=2300.0, night_store_nights=0):
    out = df.copy()
    out["gmv"] = get_col(out, ["gmv", "order_value", "gross_amount", "amount"])
    out["discount"] = get_col(out, ["discount", "promo_discount", "discount_amount"])
    out["delivery_fee"] = get_col(out, ["delivery_fee", "del_fee"])
    out["refund"] = get_col(out, ["refund_amount"])
    out["rider_cost"] = get_col(out, ["rider_cost", "rider_cost_per_order", "cost_per_order"])

    out["net_gmv"] = out["gmv"] - out["refund"]
    out["net_revenue"] = gross_margin * (out["gmv"] - out["discount"]) + out["delivery_fee"]
    out["packaging_cost"] = packaging_cost

    out["allocated_store_cost"] = 0.0
    if night_store_nights > 0:
        n_night = max(int(out["is_night"].sum()), 1)
        out.loc[out["is_night"], "allocated_store_cost"] = (night_store_nights * night_store_cost) / n_night

    out["contribution_margin"] = (
        out["net_revenue"] - out["rider_cost"] - out["packaging_cost"] - out["allocated_store_cost"]
    )
    return out


def run_ab_test(df, group_col=None, user_col="customer_id"):
    launch = df[df["since_launch"] == True].copy()
    if group_col is None:
        group_col = next((c for c in ["experiment_group", "group", "variant", "arm"] if c in launch.columns), None)
    if not group_col or user_col not in launch.columns:
        return None

    user_agg = (
        launch.groupby([user_col, group_col])
        .agg(
            night_orders=("is_night", "sum"),
            gmv=("gmv", "sum"),
            margin=("contribution_margin", "sum"),
        )
        .reset_index()
    )
    user_agg["converted_night"] = (user_agg["night_orders"] > 0).astype(int)
    groups = user_agg[group_col].dropna().unique()
    if len(groups) < 2:
        return None

    treat_name = next((g for g in groups if "free" in str(g).lower() or "treat" in str(g).lower()), groups[0])
    ctrl_name = next((g for g in groups if g != treat_name), groups[1])
    t = user_agg[user_agg[group_col] == treat_name]
    c = user_agg[user_agg[group_col] == ctrl_name]

    def diff_ci(col):
        tv, cv = t[col].values, c[col].values
        diff = tv.mean() - cv.mean()
        se = np.sqrt(tv.var(ddof=1) / max(len(tv), 1) + cv.var(ddof=1) / max(len(cv), 1))
        _, p = stats.ttest_ind(tv, cv, equal_var=False)
        lift = (diff / cv.mean() * 100) if cv.mean() != 0 else np.nan
        return {
            "metric": col,
            "treatment_mean": round(float(tv.mean()), 4),
            "control_mean": round(float(cv.mean()), 4),
            "diff": round(float(diff), 4),
            "ci_95": f"({diff - 1.96 * se:.4f}, {diff + 1.96 * se:.4f})",
            "lift_pct": round(float(lift), 2),
            "p_value": round(float(p), 5),
        }

    weekly = (
        launch.groupby(["week_start", group_col])
        .agg(night_orders=("is_night", "sum"), users=(user_col, "nunique"))
        .reset_index()
    )
    weekly["night_orders_per_user"] = weekly["night_orders"] / weekly["users"].replace(0, np.nan)
    return {
        "group_col": group_col,
        "sample_ratio": {str(treat_name): int(len(t)), str(ctrl_name): int(len(c))},
        "tests": [diff_ci(m) for m in ["converted_night", "night_orders", "gmv", "margin"]],
        "weekly_trend": weekly,
    }
