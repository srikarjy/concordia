from __future__ import annotations

import numpy as np
import pytest
from scripts.run_cll_evaluation import (
    _assert_disjoint_ids,
    _auroc,
    _fit_logistic,
    _fold_features,
    _metrics,
    _read_matrix,
    _stratified_folds,
    _validate_alignment,
)


def test_stratified_folds_keep_both_classes_in_each_partition() -> None:
    y = np.array([0] * 20 + [1] * 20)
    folds = _stratified_folds(y, 17)
    assert len(folds) == 5
    assert all(set(y[test]) == {0, 1} for _train, test in folds)


def test_fold_feature_selection_does_not_depend_on_held_out_values() -> None:
    train = np.array([[0.0, 1.0, 10.0], [1.0, 2.0, 20.0], [2.0, 3.0, 30.0]])
    test = np.array([[3.0, 4.0, 40.0]])
    first_train, first_test, _first_train_mask, _first_test_mask = _fold_features(train, test, 2)
    changed_test = np.array([[3000.0, -4000.0, 5000.0]])
    second_train, second_test, _second_train_mask, _second_test_mask = _fold_features(train, changed_test, 2)
    np.testing.assert_array_equal(first_train, second_train)
    assert not np.array_equal(first_test, second_test)


def test_auc_ties_and_metrics_are_explicit() -> None:
    y = np.array([0, 1, 0, 1])
    p = np.array([0.5, 0.5, 0.5, 0.5])
    assert _auroc(y, p) == 0.5
    metrics = _metrics(y, p)
    assert metrics["n"] == 4
    assert metrics["balanced_accuracy"] == 0.5


def test_target_like_feature_and_alignment_controls_reject_negative_controls(tmp_path) -> None:
    target_path = tmp_path / "target.tsv"
    target_path.write_text("sample_id\trna__1\tIGHV_status\nP1\t1\t1\n")
    with pytest.raises(ValueError, match="target-like"):
        _read_matrix(target_path)
    with pytest.raises(ValueError, match="aligned"):
        _validate_alignment(["P1", "P2"], ["P2", "P1"])
    with pytest.raises(ValueError, match="overlap"):
        _assert_disjoint_ids(["P1", "P2"], ["P2", "P3"])


def test_shuffled_labels_remove_signal_in_a_controlled_small_example() -> None:
    rng = np.random.default_rng(7)
    x = rng.normal(size=(80, 2))
    y = (x[:, 0] + rng.normal(scale=0.15, size=80) > 0).astype(int)
    fitted = _fit_logistic(x, y)
    probabilities = 1.0 / (1.0 + np.exp(-np.column_stack([np.ones(len(x)), x]) @ fitted))
    observed = _metrics(y, probabilities)["auroc"]
    null_values = []
    for seed in range(20):
        shuffled = y.copy()
        np.random.default_rng(seed).shuffle(shuffled)
        null_values.append(float(_metrics(shuffled, probabilities)["auroc"]))
    assert observed is not None and observed > 0.9
    assert abs(float(np.mean(null_values)) - 0.5) < 0.08
