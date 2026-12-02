from __future__ import annotations

import numpy as np
from scripts.run_cll_evaluation import _auroc, _fold_features, _metrics, _stratified_folds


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
