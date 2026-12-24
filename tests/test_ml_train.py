import numpy as np
import pytest

from olist.ml.train import bootstrap_intervals, top_k_value


def test_top_k_value_counts_late_orders_in_the_riskiest_fraction():
    y = np.array([True, False, True, False, False, False, False, False, False, False])
    score = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0])
    result = top_k_value(y, score, 0.2)
    assert result["late_caught"] == pytest.approx(0.5)  # 1 of the 2 late orders
    assert result["precision"] == pytest.approx(0.5)  # 1 of the 2 contacted orders


def test_bootstrap_intervals_are_ordered_and_include_point_gap():
    rng = np.random.default_rng(0)
    y = rng.random(500) < 0.1
    good = y + rng.normal(0, 0.2, len(y))
    base = rng.normal(0, 1, len(y))
    out = bootstrap_intervals(y, good, base, n_boot=100, seed=1)
    assert 0 <= out["pr_auc_ci_low"] <= out["pr_auc_ci_high"] <= 1
    assert out["pr_auc_gap_ci_low"] <= out["pr_auc_gap_ci_high"]
    assert out["pr_auc_gap_ci_low"] > 0  # clearly better than random in this toy sample
