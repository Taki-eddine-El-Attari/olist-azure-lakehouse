"""Simple monthly drift monitoring for the late-delivery model.

For each purchase month: observed late rate (when labels are known), mean predicted risk, predicted late
share, and the mean and PSI (vs the pre-test reference period) of a few key features. The late-rate spikes
of February-March 2018 make a clear test case: predicted risk should not jump as much as the actual rate.
"""

import numpy as np
import pandas as pd

from olist.ml.features import TEST_START

KEY_FEATURES = ["estimated_days", "distance_km", "freight_ratio", "seller_prior_late_rate",
                "recent_late_rate_30d"]


def psi(reference, current, bins: int = 10) -> float:
    """Population Stability Index between reference and current distributions (quantile bins)."""
    ref = pd.Series(reference).dropna().to_numpy(dtype=float)
    cur = pd.Series(current).dropna().to_numpy(dtype=float)
    if len(ref) < bins or len(cur) == 0:
        return np.nan
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    ref_share = np.clip(np.histogram(ref, bins=edges)[0] / len(ref), 1e-6, None)
    cur_share = np.clip(np.histogram(cur, bins=edges)[0] / len(cur), 1e-6, None)
    return float(np.sum((cur_share - ref_share) * np.log(cur_share / ref_share)))


def monthly_drift(features: pd.DataFrame, predictions: pd.DataFrame,
                  key_features: list[str] = KEY_FEATURES) -> pd.DataFrame:
    """One row per purchase month, joining features and out-of-sample / in-sample predictions by order_id."""
    data = features[["order_id", "purchase_ts", "is_late", *key_features]].merge(
        predictions[["order_id", "proba_late", "predicted_late"]], on="order_id", how="left")
    data["month"] = data["purchase_ts"].dt.strftime("%Y-%m")
    reference = data[data["purchase_ts"] < TEST_START]
    rows = []
    for month, g in data.groupby("month", sort=True):
        labeled = g["is_late"].dropna()
        row = {
            "month": month,
            "orders": int(len(g)),
            "labeled_orders": int(len(labeled)),
            "late_rate": float(labeled.mean()) if len(labeled) else np.nan,
            "mean_predicted_risk": float(g["proba_late"].mean()),
            "predicted_late_rate": float(g["predicted_late"].astype(float).mean()),
        }
        for feature in key_features:
            row[f"mean_{feature}"] = float(g[feature].mean())
            row[f"psi_{feature}"] = psi(reference[feature], g[feature])
        rows.append(row)
    return pd.DataFrame(rows)
