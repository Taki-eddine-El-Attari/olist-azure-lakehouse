import numpy as np
import pandas as pd
import pytest

from olist.ml.monitor import monthly_drift, psi


def test_psi_is_zero_for_identical_and_positive_for_shifted_distributions():
    x = np.arange(100, dtype=float)
    assert psi(x, x, bins=5) == pytest.approx(0.0)
    assert psi(x, x + 50, bins=5) > 0


def test_monthly_drift_tracks_late_rate_risk_and_features():
    months = ["2018-01"] * 20 + ["2018-02"] * 20
    features = pd.DataFrame({
        "order_id": [str(i) for i in range(40)],
        "purchase_ts": pd.to_datetime(["2018-01-15"] * 20 + ["2018-02-15"] * 20),
        "is_late": [True] * 2 + [False] * 18 + [True] * 8 + [False] * 12,
        "estimated_days": np.arange(40, dtype=float),
        "distance_km": np.arange(40, dtype=float),
        "freight_ratio": np.full(40, 0.1),
        "seller_prior_late_rate": np.full(40, 0.05),
        "recent_late_rate_30d": np.full(40, 0.05),
    })
    predictions = pd.DataFrame({
        "order_id": features["order_id"],
        "proba_late": np.linspace(0.01, 0.4, 40),
        "predicted_late": np.arange(40) >= 32,
    })
    table = monthly_drift(features, predictions, key_features=["estimated_days", "distance_km"])
    assert table["month"].tolist() == months[::20]
    assert table.loc[0, "late_rate"] == pytest.approx(0.1)
    assert table.loc[1, "late_rate"] == pytest.approx(0.4)
    assert table.loc[1, "mean_predicted_risk"] > table.loc[0, "mean_predicted_risk"]
    assert table.loc[1, "predicted_late_rate"] == pytest.approx(0.4)
    assert table["psi_estimated_days"].notna().all()
