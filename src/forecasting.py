import numpy as np
import pandas as pd


def forecast_night_demand(df, weeks_ahead=4):
    night = df[df["is_night"] == True].copy()
    weekly = night.groupby("week_start").size().reset_index(name="night_orders")
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    weekly = weekly.sort_values("week_start").reset_index(drop=True)
    if len(weekly) < 3:
        return weekly, pd.DataFrame()
    x = np.arange(len(weekly))
    y = weekly["night_orders"].values
    slope, intercept = np.polyfit(x, y, 1)
    last_date = weekly["week_start"].iloc[-1]
    future = [
        {
            "week_start": last_date + pd.Timedelta(weeks=i),
            "night_orders": round(max(0.0, float(intercept + slope * (len(weekly) - 1 + i))), 0),
            "type": "Forecast",
        }
        for i in range(1, weeks_ahead + 1)
    ]
    weekly["type"] = "Actual"
    return weekly, pd.DataFrame(future)


def day_order_halo_effect(df, user_col="customer_id"):
    launch = df[df["since_launch"] == True].copy()
    if user_col not in launch.columns:
        return pd.DataFrame()
    ub = (
        launch.groupby(user_col)
        .agg(night_orders=("is_night", "sum"), day_orders=("is_night", lambda s: int((~s).sum())))
        .reset_index()
    )
    ub["segment"] = np.where(ub["night_orders"] > 0, "Night Users", "Day-Only Users")
    return (
        ub.groupby("segment")
        .agg(users=(user_col, "count"), avg_day_orders=("day_orders", "mean"), avg_night_orders=("night_orders", "mean"))
        .reset_index()
    )
