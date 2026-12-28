"""Pure Python 3.11 ML & Exact 256-Subset Shapley Fraud Detection Engine.

Implements the pipeline described in:
"Explainable AI (XAI) for Fraud Detection"
Rajeev Institute of Technology, Hassan (VTU, 2026-27)

Zero third-party dependencies: uses only Python 3.11 standard library.
"""

from __future__ import annotations

import itertools
import math
import random
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any

FEATURE_NAMES: list[str] = [
    "amount",
    "hour",
    "dist_home_km",
    "txn_last_24h",
    "amt_to_avg",
    "new_device",
    "foreign",
    "account_age_days",
]
N_FEATURES = len(FEATURE_NAMES)

FEATURE_META: list[dict[str, Any]] = [
    {
        "name": "amount",
        "label": "Transaction Amount",
        "unit": "INR",
        "type": "float",
        "min": 50.0,
        "max": 50000.0,
        "step": 10.0,
        "default": 1250.0,
        "description": "Transaction monetary value",
    },
    {
        "name": "hour",
        "label": "Hour of Day",
        "unit": "hr",
        "type": "int",
        "min": 0,
        "max": 23,
        "step": 1,
        "default": 14,
        "description": "Hour of day, 0 to 23",
    },
    {
        "name": "dist_home_km",
        "label": "Distance from Home",
        "unit": "km",
        "type": "float",
        "min": 0.0,
        "max": 400.0,
        "step": 0.5,
        "default": 6.5,
        "description": "Distance from home location",
    },
    {
        "name": "txn_last_24h",
        "label": "Transactions (24h)",
        "unit": "txns",
        "type": "int",
        "min": 0,
        "max": 20,
        "step": 1,
        "default": 2,
        "description": "Transactions in previous 24 hours",
    },
    {
        "name": "amt_to_avg",
        "label": "Amount / Avg Ratio",
        "unit": "x",
        "type": "float",
        "min": 0.1,
        "max": 10.0,
        "step": 0.05,
        "default": 1.0,
        "description": "Amount relative to usual spending",
    },
    {
        "name": "new_device",
        "label": "New Device",
        "unit": "binary",
        "type": "binary",
        "min": 0,
        "max": 1,
        "step": 1,
        "default": 0,
        "description": "1 if device not seen before",
    },
    {
        "name": "foreign",
        "label": "International",
        "unit": "binary",
        "type": "binary",
        "min": 0,
        "max": 1,
        "step": 1,
        "default": 0,
        "description": "1 if international transaction",
    },
    {
        "name": "account_age_days",
        "label": "Account Age",
        "unit": "days",
        "type": "int",
        "min": 1,
        "max": 2500,
        "step": 1,
        "default": 620,
        "description": "Age of the account in days",
    },
]

FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(FEATURE_NAMES)}

MODEL_LABELS: dict[str, str] = {
    "logistic_regression": "Logistic Regression",
    "random_forest": "Random Forest",
    "gradient_boosting": "Gradient Boosting",
}

MODEL_DESCRIPTIONS: dict[str, str] = {
    "logistic_regression": "Linear log-odds baseline with standardized features and balanced class weights (55 epochs).",
    "random_forest": "Ensemble of 18 randomized depth-5 trees with balanced class weighting and bootstrap sampling.",
    "gradient_boosting": "Sequential boosted ensemble of 44 depth-3 trees minimizing binary log-loss (learning rate 0.14).",
}

# Offline scikit-learn reference values from the attached PDF report (Chapter 7, Tables 7.1 & 7.2)
OFFLINE_REPORT_REFERENCE: dict[str, Any] = {
    "dataset": {"total": 40000, "frauds": 605, "fraud_rate": 0.015125, "train": 22400, "val": 5600, "test": 12000, "test_frauds": 181},
    "selected_model": "gradient_boosting",
    "models": [
        {
            "model_id": "logistic_regression",
            "name": "Logistic Regression",
            "precision": 0.202,
            "recall": 0.376,
            "f1": 0.263,
            "roc_auc": 0.873,
            "pr_auc": 0.224,
        },
        {
            "model_id": "random_forest",
            "name": "Random Forest",
            "precision": 0.261,
            "recall": 0.331,
            "f1": 0.292,
            "roc_auc": 0.846,
            "pr_auc": 0.210,
        },
        {
            "model_id": "gradient_boosting",
            "name": "Gradient Boosting",
            "precision": 0.313,
            "recall": 0.337,
            "f1": 0.324,
            "roc_auc": 0.863,
            "pr_auc": 0.245,
            "threshold": 0.135,
            "confusion_matrix": {"tn": 11685, "fp": 134, "fn": 120, "tp": 61},
            "accuracy": 0.979,
        },
    ],
    "thresholds": [
        {"threshold": 0.050, "alerts": 586, "frauds_caught": 95, "precision": 0.162, "recall": 0.525},
        {"threshold": 0.100, "alerts": 265, "frauds_caught": 67, "precision": 0.253, "recall": 0.370},
        {"threshold": 0.135, "alerts": 195, "frauds_caught": 61, "precision": 0.313, "recall": 0.337},
        {"threshold": 0.250, "alerts": 97, "frauds_caught": 40, "precision": 0.412, "recall": 0.221},
        {"threshold": 0.500, "alerts": 24, "frauds_caught": 17, "precision": 0.708, "recall": 0.094},
    ],
    "fig_7_3": {
        "score": 0.944,
        "base": -5.014,
        "output": 2.818,
        "threshold": 0.135,
        "counterfactual_score": 0.839,
    },
}

# Precomputed 256-subset coalition Shapley geometry (exact Appendix formulation)
ALL_MASKS: list[tuple[int, ...]] = list(itertools.product((0, 1), repeat=N_FEATURES))
MASK_INDEX: dict[tuple[int, ...], int] = {m: i for i, m in enumerate(ALL_MASKS)}
MASK_SIZES: list[int] = [sum(m) for m in ALL_MASKS]
FACTORIALS: list[int] = [math.factorial(k) for k in range(N_FEATURES + 1)]
SHAP_WEIGHTS: list[float] = [
    (FACTORIALS[s] * FACTORIALS[N_FEATURES - s - 1]) / FACTORIALS[N_FEATURES]
    for s in range(N_FEATURES)
]
MASK_TRANSITIONS: list[list[tuple[int, int, float]]] = []
for _i, _m in enumerate(ALL_MASKS):
    _s = MASK_SIZES[_i]
    _row: list[tuple[int, int, float]] = []
    if _s < N_FEATURES:
        _w = SHAP_WEIGHTS[_s]
        for _j in range(N_FEATURES):
            if _m[_j] == 0:
                _m2 = list(_m)
                _m2[_j] = 1
                _row.append((_j, MASK_INDEX[tuple(_m2)], _w))
    MASK_TRANSITIONS.append(_row)

# Precompute bit-indexed masks for ultra-fast tree evaluation
MASK_BITS: list[int] = [sum(m[j] << j for j in range(N_FEATURES)) for m in ALL_MASKS]
# Features present in each mask
MASK_ON_FEATURES: list[tuple[int, ...]] = [
    tuple(j for j in range(N_FEATURES) if m[j] == 1) for m in ALL_MASKS
]

ALLOWED_DECISIONS = {"confirm_fraud", "false_alarm", "escalate"}


def sigmoid(z: float) -> float:
    if z >= 35.0:
        return 1.0 - 1e-15
    if z <= -35.0:
        return 1e-15
    return 1.0 / (1.0 + math.exp(-z))


def logit_from_prob(p: float) -> float:
    pc = min(max(p, 1e-6), 1.0 - 1e-6)
    return math.log(pc / (1.0 - pc))


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _sample_gamma_int(rng: random.Random, k: int, scale: float) -> float:
    total = 0.0
    for _ in range(k):
        u = rng.random()
        if u < 1e-12:
            u = 1e-12
        total -= math.log(u)
    return total * scale


def generate_synthetic_data(n_rows: int = 40000, seed: int = 42) -> tuple[list[tuple[float, ...]], list[int]]:
    """Generate 40,000 synthetic card transactions over 8 attributes (seed=42)."""
    rng = random.Random(seed)
    X: list[tuple[float, ...]] = []
    y: list[int] = []

    for _ in range(n_rows):
        # Realistic card transaction distributions
        amt = math.exp(rng.gauss(7.15, 1.15))
        amount = round(clamp(amt, 50.0, 48000.0), 2)

        # Slightly bimodal diurnal spending curve (quiet 0-5h, active 9-21h)
        if rng.random() < 0.14:
            hour = rng.randint(0, 5)
        elif rng.random() < 0.72:
            hour = rng.randint(9, 21)
        else:
            hour = rng.choice([6, 7, 8, 22, 23])

        dist_home_km = round(clamp(_sample_gamma_int(rng, 1, 14.5), 0.0, 380.0), 3)
        if rng.random() < 0.04:
            dist_home_km = round(clamp(dist_home_km + rng.uniform(55.0, 210.0), 0.0, 395.0), 3)

        # Poisson-like small count for txn_last_24h
        lam = 2.1
        L = math.exp(-lam)
        k = 0
        p = 1.0
        while p > L and k < 18:
            k += 1
            p *= rng.random()
        txn_last_24h = max(0, k - 1)

        amt_to_avg = round(clamp(math.exp(rng.gauss(-0.08, 0.56)), 0.1, 9.5), 3)
        new_device = 1 if rng.random() < 0.095 else 0
        foreign = 1 if rng.random() < 0.055 else 0
        account_age_days = int(clamp(_sample_gamma_int(rng, 2, 275.0), 2.0, 2400.0))

        # Logistic risk function producing ~1.6%-1.75% fraud with non-linear interactions
        night_risk = 1.0 if (hour <= 4 or hour == 23) else (0.35 if hour == 5 else 0.0)
        z = (
            -5.24
            + 0.000018 * amount
            + 1.32 * night_risk
            + 0.017 * dist_home_km
            + 0.145 * txn_last_24h
            + 0.72 * (amt_to_avg - 1.0)
            + 1.15 * new_device
            + 1.02 * foreign
            - 0.0021 * account_age_days
            + 1.15 * (1.0 if (dist_home_km > 40.0 and amt_to_avg > 1.8) else 0.0)
            + 0.85 * (1.0 if (foreign == 1 and night_risk > 0.5) else 0.0)
            + 0.85 * (1.0 if (new_device == 1 and account_age_days < 200) else 0.0)
        )
        prob = sigmoid(z)
        label = 1 if rng.random() < prob else 0

        X.append((
            amount,
            float(hour),
            dist_home_km,
            float(txn_last_24h),
            amt_to_avg,
            float(new_device),
            float(foreign),
            float(account_age_days),
        ))
        y.append(label)

    return X, y


def stratified_split(
    X: list[tuple[float, ...]],
    y: list[int],
    seed: int = 42,
) -> tuple[
    list[tuple[float, ...]], list[int],
    list[tuple[float, ...]], list[int],
    list[tuple[float, ...]], list[int],
    list[int],
]:
    """Stratified split: 56% train (22,400), 14% val (5,600), 30% test (12,000)."""
    rng = random.Random(seed)
    pos_idx = [i for i, label in enumerate(y) if label == 1]
    neg_idx = [i for i, label in enumerate(y) if label == 0]
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)

    def split_three(indices: list[int]) -> tuple[list[int], list[int], list[int]]:
        n = len(indices)
        n_test = int(round(n * 0.30))
        n_val = int(round(n * 0.14))
        test_i = indices[:n_test]
        val_i = indices[n_test : n_test + n_val]
        train_i = indices[n_test + n_val :]
        return train_i, val_i, test_i

    p_tr, p_va, p_te = split_three(pos_idx)
    n_tr, n_va, n_te = split_three(neg_idx)

    tr_idx = p_tr + n_tr
    va_idx = p_va + n_va
    te_idx = p_te + n_te
    rng.shuffle(tr_idx)
    rng.shuffle(va_idx)
    rng.shuffle(te_idx)

    X_train = [X[i] for i in tr_idx]
    y_train = [y[i] for i in tr_idx]
    X_val = [X[i] for i in va_idx]
    y_val = [y[i] for i in va_idx]
    X_test = [X[i] for i in te_idx]
    y_test = [y[i] for i in te_idx]
    return X_train, y_train, X_val, y_val, X_test, y_test, te_idx


class LogisticRegressionModel:
    """Balanced-weight Logistic Regression with internal standardization."""

    def __init__(self, lr: float = 0.25, l2: float = 0.002, epochs: int = 55) -> None:
        self.lr = lr
        self.l2 = l2
        self.epochs = epochs
        self.means: list[float] = [0.0] * N_FEATURES
        self.stds: list[float] = [1.0] * N_FEATURES
        self.weights: list[float] = [0.0] * N_FEATURES
        self.bias: float = 0.0
        self._scaled_w: list[float] = [0.0] * N_FEATURES
        self._raw_bias: float = 0.0

    def fit(self, X: list[tuple[float, ...]], y: list[int]) -> LogisticRegressionModel:
        n = len(X)
        means = [0.0] * N_FEATURES
        for row in X:
            for j in range(N_FEATURES):
                means[j] += row[j]
        means = [m / n for m in means]

        vars_ = [0.0] * N_FEATURES
        for row in X:
            for j in range(N_FEATURES):
                d = row[j] - means[j]
                vars_[j] += d * d
        stds = [math.sqrt(v / n) or 1.0 for v in vars_]
        self.means = means
        self.stds = stds

        # Pre-standardize rows into flat tuples for speed
        inv_s = [1.0 / s for s in stds]
        Xs = [tuple((row[j] - means[j]) * inv_s[j] for j in range(N_FEATURES)) for row in X]

        n_pos = sum(y)
        n_neg = n - n_pos
        w_pos = n / (2.0 * max(n_pos, 1))
        w_neg = n / (2.0 * max(n_neg, 1))
        sample_w = [w_pos if yi == 1 else w_neg for yi in y]

        weights = [0.0] * N_FEATURES
        bias = 0.0

        # Subsample-free full-batch gradient descent with momentum (fast on 22.4k x 8)
        vw = [0.0] * N_FEATURES
        vb = 0.0
        inv_n = 1.0 / n
        lr = self.lr
        l2 = self.l2

        for _ in range(self.epochs):
            gw = [0.0] * N_FEATURES
            gb = 0.0
            w0, w1, w2, w3, w4, w5, w6, w7 = weights
            for i in range(n):
                r = Xs[i]
                z = (
                    bias
                    + w0 * r[0] + w1 * r[1] + w2 * r[2] + w3 * r[3]
                    + w4 * r[4] + w5 * r[5] + w6 * r[6] + w7 * r[7]
                )
                p = 1.0 / (1.0 + math.exp(-z)) if -35.0 < z < 35.0 else (1.0 if z >= 35.0 else 0.0)
                diff = (p - y[i]) * sample_w[i]
                gb += diff
                gw[0] += diff * r[0]
                gw[1] += diff * r[1]
                gw[2] += diff * r[2]
                gw[3] += diff * r[3]
                gw[4] += diff * r[4]
                gw[5] += diff * r[5]
                gw[6] += diff * r[6]
                gw[7] += diff * r[7]

            vb = 0.65 * vb + (gb * inv_n)
            bias -= lr * vb
            for j in range(N_FEATURES):
                g = gw[j] * inv_n + l2 * weights[j]
                vw[j] = 0.65 * vw[j] + g
                weights[j] -= lr * vw[j]

        self.weights = weights
        self.bias = bias
        # Absorb standardization into raw-space linear parameters for exact fast Shapley
        self._scaled_w = [weights[j] / stds[j] for j in range(N_FEATURES)]
        self._raw_bias = bias - sum(weights[j] * means[j] / stds[j] for j in range(N_FEATURES))
        return self

    def contrib_terms(self, x: tuple[float, ...] | list[float]) -> list[float]:
        sw = self._scaled_w
        return [sw[j] * x[j] for j in range(N_FEATURES)]

    def predict_log_odds_one(self, x: tuple[float, ...] | list[float]) -> float:
        sw = self._scaled_w
        return (
            self._raw_bias
            + sw[0] * x[0] + sw[1] * x[1] + sw[2] * x[2] + sw[3] * x[3]
            + sw[4] * x[4] + sw[5] * x[5] + sw[6] * x[6] + sw[7] * x[7]
        )

    def predict_proba_one(self, x: tuple[float, ...] | list[float]) -> float:
        return sigmoid(self.predict_log_odds_one(x))

    def predict_proba(self, X: list[tuple[float, ...]]) -> list[float]:
        sw = self._scaled_w
        rb = self._raw_bias
        out: list[float] = []
        for x in X:
            z = (
                rb
                + sw[0] * x[0] + sw[1] * x[1] + sw[2] * x[2] + sw[3] * x[3]
                + sw[4] * x[4] + sw[5] * x[5] + sw[6] * x[6] + sw[7] * x[7]
            )
            out.append(sigmoid(z))
        return out


# Flat tuple tree format:
# Leaf node: ( -1, value )
# Split node: ( feat_idx, threshold, left_node, right_node )
TreeNode = tuple[Any, ...]


def _compute_quantile_bins(X: list[tuple[float, ...]], n_bins: int = 16) -> list[list[float]]:
    n = len(X)
    thresholds: list[list[float]] = []
    for j in range(N_FEATURES):
        col = sorted(row[j] for row in X)
        unique_check = col[0] == col[-1]
        if unique_check:
            thresholds.append([])
            continue
        # Detect binary features cleanly
        if j in (5, 6):
            thresholds.append([0.5])
            continue
        t_list: list[float] = []
        for b in range(1, n_bins):
            idx = int(b * n / n_bins)
            val = col[idx]
            if not t_list or val > t_list[-1]:
                t_list.append(val)
        thresholds.append(t_list)
    return thresholds


def _prebin_matrix(X: list[tuple[float, ...]], thresholds: list[list[float]]) -> list[list[int]]:
    """Pre-compute integer bin index columns (column-major) for fast histogram splits."""
    n = len(X)
    cols: list[list[int]] = []
    for f in range(N_FEATURES):
        thrs = thresholds[f]
        col = [0] * n
        if thrs:
            n_t = len(thrs)
            if n_t == 1:
                t0 = thrs[0]
                for i in range(n):
                    if X[i][f] > t0:
                        col[i] = 1
            else:
                for i in range(n):
                    val = X[i][f]
                    b = 0
                    while b < n_t and val > thrs[b]:
                        b += 1
                    col[i] = b
        cols.append(col)
    return cols


def _eval_tree(node: TreeNode, x: tuple[float, ...] | list[float]) -> float:
    while node[0] != -1:
        node = node[2] if x[node[0]] <= node[1] else node[3]
    return node[1]


def _build_gini_tree(
    indices: list[int],
    bin_cols: list[list[int]],
    y: list[int],
    sample_w: list[float],
    thresholds: list[list[float]],
    depth: int,
    max_depth: int,
    min_samples_leaf: int,
    feat_subset_size: int,
    rng: random.Random,
) -> TreeNode:
    total_w = 0.0
    pos_w = 0.0
    for i in indices:
        wi = sample_w[i]
        total_w += wi
        if y[i] == 1:
            pos_w += wi

    if total_w <= 0.0:
        return (-1, 0.015)

    p = pos_w / total_w
    p_smooth = (pos_w + 0.02) / (total_w + 0.04)

    if depth >= max_depth or len(indices) < min_samples_leaf * 2 or p <= 1e-4 or p >= 1.0 - 1e-4:
        return (-1, p_smooth)

    parent_gini = 2.0 * p * (1.0 - p)
    best_gain = 1e-6
    best_feat = -1
    best_bin = 0
    best_thr = 0.0

    feats = rng.sample(range(N_FEATURES), feat_subset_size)
    n_idx = len(indices)
    inv_tw = 1.0 / total_w
    for f in feats:
        thrs = thresholds[f]
        if not thrs:
            continue
        k = len(thrs) + 1
        bin_tot = [0.0] * k
        bin_pos = [0.0] * k
        bin_cnt = [0] * k
        bcol = bin_cols[f]
        for i in indices:
            b = bcol[i]
            wi = sample_w[i]
            bin_tot[b] += wi
            bin_cnt[b] += 1
            if y[i] == 1:
                bin_pos[b] += wi

        lt = 0.0
        lp = 0.0
        lc = 0
        for b in range(len(thrs)):
            lt += bin_tot[b]
            lp += bin_pos[b]
            lc += bin_cnt[b]
            rc = n_idx - lc
            if lc < min_samples_leaf or rc < min_samples_leaf:
                continue
            rt = total_w - lt
            rp = pos_w - lp
            if lt <= 0.0 or rt <= 0.0:
                continue
            pl = lp / lt
            pr = rp / rt
            gini = (lt * inv_tw) * (2.0 * pl * (1.0 - pl)) + (rt * inv_tw) * (2.0 * pr * (1.0 - pr))
            gain = parent_gini - gini
            if gain > best_gain:
                best_gain = gain
                best_feat = f
                best_bin = b
                best_thr = thrs[b]

    if best_feat == -1:
        return (-1, p_smooth)

    bcol = bin_cols[best_feat]
    left_idx = [i for i in indices if bcol[i] <= best_bin]
    right_idx = [i for i in indices if bcol[i] > best_bin]
    if len(left_idx) < min_samples_leaf or len(right_idx) < min_samples_leaf:
        return (-1, p_smooth)

    left_node = _build_gini_tree(
        left_idx, bin_cols, y, sample_w, thresholds, depth + 1, max_depth, min_samples_leaf, feat_subset_size, rng
    )
    right_node = _build_gini_tree(
        right_idx, bin_cols, y, sample_w, thresholds, depth + 1, max_depth, min_samples_leaf, feat_subset_size, rng
    )
    return (best_feat, best_thr, left_node, right_node)


class RandomForestModel:
    """Balanced-weight Random Forest using histogram-binned Gini trees."""

    def __init__(self, n_trees: int = 18, max_depth: int = 5, seed: int = 42) -> None:
        self.n_trees = n_trees
        self.max_depth = max_depth
        self.seed = seed
        self.trees: list[TreeNode] = []

    def fit(
        self,
        X: list[tuple[float, ...]],
        y: list[int],
        thresholds: list[list[float]] | None = None,
        bin_cols: list[list[int]] | None = None,
    ) -> RandomForestModel:
        rng = random.Random(self.seed)
        n = len(X)
        n_pos = sum(y)
        n_neg = n - n_pos
        w_pos = n / (2.0 * max(n_pos, 1))
        w_neg = n / (2.0 * max(n_neg, 1))
        sample_w = [w_pos if yi == 1 else w_neg for yi in y]

        if thresholds is None:
            thresholds = _compute_quantile_bins(X, n_bins=12)
        if bin_cols is None:
            bin_cols = _prebin_matrix(X, thresholds)
        self.trees = []
        sub_size = int(n * 0.45)
        for _ in range(self.n_trees):
            boot = [rng.randrange(n) for _ in range(sub_size)]
            tree = _build_gini_tree(
                boot, bin_cols, y, sample_w, thresholds, 0, self.max_depth, 28, 3, rng
            )
            self.trees.append(tree)
        return self

    def predict_proba_one(self, x: tuple[float, ...] | list[float]) -> float:
        s = 0.0
        for tree in self.trees:
            s += _eval_tree(tree, x)
        return s / len(self.trees)

    def predict_log_odds_one(self, x: tuple[float, ...] | list[float]) -> float:
        return logit_from_prob(self.predict_proba_one(x))

    def predict_proba(self, X: list[tuple[float, ...]]) -> list[float]:
        trees = self.trees
        inv_t = 1.0 / len(trees)
        out: list[float] = []
        for x in X:
            s = 0.0
            for tree in trees:
                n = tree
                while n[0] != -1:
                    n = n[2] if x[n[0]] <= n[1] else n[3]
                s += n[1]
            out.append(s * inv_t)
        return out


def _build_gb_tree(
    indices: list[int],
    bin_cols: list[list[int]],
    grads: list[float],
    hess: list[float],
    thresholds: list[list[float]],
    depth: int,
    max_depth: int,
    min_samples_leaf: int,
    reg_lambda: float = 1.5,
) -> TreeNode:
    G = 0.0
    H = 0.0
    for i in indices:
        G += grads[i]
        H += hess[i]

    leaf_val = -G / (H + reg_lambda)
    if leaf_val > 2.5:
        leaf_val = 2.5
    elif leaf_val < -2.5:
        leaf_val = -2.5

    if depth >= max_depth or len(indices) < min_samples_leaf * 2 or H < 1e-4:
        return (-1, leaf_val)

    base_score = (G * G) / (H + reg_lambda)
    best_gain = 1e-4
    best_feat = -1
    best_bin = 0
    best_thr = 0.0
    n_idx = len(indices)

    for f in range(N_FEATURES):
        thrs = thresholds[f]
        if not thrs:
            continue
        k = len(thrs) + 1
        bG = [0.0] * k
        bH = [0.0] * k
        bC = [0] * k
        bcol = bin_cols[f]
        for i in indices:
            b = bcol[i]
            bG[b] += grads[i]
            bH[b] += hess[i]
            bC[b] += 1

        lG = 0.0
        lH = 0.0
        lC = 0
        for b in range(len(thrs)):
            lG += bG[b]
            lH += bH[b]
            lC += bC[b]
            rC = n_idx - lC
            if lC < min_samples_leaf or rC < min_samples_leaf:
                continue
            rG = G - lG
            rH = H - lH
            gain = (lG * lG) / (lH + reg_lambda) + (rG * rG) / (rH + reg_lambda) - base_score
            if gain > best_gain:
                best_gain = gain
                best_feat = f
                best_bin = b
                best_thr = thrs[b]

    if best_feat == -1:
        return (-1, leaf_val)

    bcol = bin_cols[best_feat]
    left_idx = [i for i in indices if bcol[i] <= best_bin]
    right_idx = [i for i in indices if bcol[i] > best_bin]
    if len(left_idx) < min_samples_leaf or len(right_idx) < min_samples_leaf:
        return (-1, leaf_val)

    left_node = _build_gb_tree(
        left_idx, bin_cols, grads, hess, thresholds, depth + 1, max_depth, min_samples_leaf, reg_lambda
    )
    right_node = _build_gb_tree(
        right_idx, bin_cols, grads, hess, thresholds, depth + 1, max_depth, min_samples_leaf, reg_lambda
    )
    return (best_feat, best_thr, left_node, right_node)


class GradientBoostingModel:
    """Histogram-binned second-order Gradient Boosting (binary log-loss)."""

    def __init__(
        self,
        n_estimators: int = 44,
        learning_rate: float = 0.14,
        max_depth: int = 3,
        seed: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.seed = seed
        self.base_score: float = 0.0
        self.trees: list[TreeNode] = []

    def fit(
        self,
        X: list[tuple[float, ...]],
        y: list[int],
        thresholds: list[list[float]] | None = None,
        bin_cols: list[list[int]] | None = None,
    ) -> GradientBoostingModel:
        rng = random.Random(self.seed)
        n = len(X)
        pos_rate = clamp(sum(y) / n, 1e-4, 1.0 - 1e-4)
        self.base_score = math.log(pos_rate / (1.0 - pos_rate))
        raw = [self.base_score] * n
        if thresholds is None:
            thresholds = _compute_quantile_bins(X, n_bins=12)
        if bin_cols is None:
            bin_cols = _prebin_matrix(X, thresholds)
        all_indices = list(range(n))

        self.trees = []
        lr = self.learning_rate
        sub_n = int(n * 0.55)
        for _ in range(self.n_estimators):
            grads = [0.0] * n
            hess = [0.0] * n
            for i in range(n):
                p = sigmoid(raw[i])
                grads[i] = p - y[i]
                hess[i] = max(p * (1.0 - p), 1e-4)

            sub_idx = rng.sample(all_indices, sub_n)
            tree = _build_gb_tree(
                sub_idx, bin_cols, grads, hess, thresholds, 0, self.max_depth, 30, reg_lambda=1.8
            )
            self.trees.append(tree)
            for i in range(n):
                node = tree
                xi = X[i]
                while node[0] != -1:
                    node = node[2] if xi[node[0]] <= node[1] else node[3]
                raw[i] += lr * node[1]
        return self

    def predict_log_odds_one(self, x: tuple[float, ...] | list[float]) -> float:
        s = self.base_score
        lr = self.learning_rate
        for tree in self.trees:
            n = tree
            while n[0] != -1:
                n = n[2] if x[n[0]] <= n[1] else n[3]
            s += lr * n[1]
        return s

    def predict_proba_one(self, x: tuple[float, ...] | list[float]) -> float:
        return sigmoid(self.predict_log_odds_one(x))

    def predict_proba(self, X: list[tuple[float, ...]]) -> list[float]:
        out: list[float] = []
        base = self.base_score
        lr = self.learning_rate
        trees = self.trees
        for x in X:
            s = base
            for tree in trees:
                n = tree
                while n[0] != -1:
                    n = n[2] if x[n[0]] <= n[1] else n[3]
                s += lr * n[1]
            out.append(sigmoid(s))
        return out


def confusion_and_metrics(y_true: list[int], probs: list[float], threshold: float) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    for yt, pr in zip(y_true, probs):
        pred = 1 if pr >= threshold else 0
        if yt == 1:
            if pred == 1:
                tp += 1
            else:
                fn += 1
        else:
            if pred == 1:
                fp += 1
            else:
                tn += 1
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / max(len(y_true), 1)
    return {
        "threshold": round(threshold, 4),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alerts": tp + fp,
        "frauds_caught": tp,
        "total_frauds": tp + fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
    }


def compute_roc_and_pr_auc(y_true: list[int], probs: list[float]) -> tuple[float, float, list[dict[str, float]]]:
    """Compute exact ROC-AUC, average precision (PR-AUC), and sampled PR curve."""
    order = sorted(range(len(y_true)), key=lambda i: probs[i], reverse=True)
    n_pos = sum(y_true)
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5, 0.0, []

    tp = 0
    fp = 0
    roc_area = 0.0
    prev_fp = 0
    prev_tp = 0
    ap = 0.0
    prev_rec = 0.0

    pr_points: list[dict[str, float]] = [{"recall": 0.0, "precision": 1.0}]
    step_stride = max(1, len(order) // 90)
    last_added_rec = 0.0

    for rank, idx in enumerate(order, start=1):
        if y_true[idx] == 1:
            tp += 1
        else:
            fp += 1
        rec = tp / n_pos
        prec = tp / (tp + fp)
        if y_true[idx] == 1:
            ap += (rec - prev_rec) * prec
            prev_rec = rec
        if fp != prev_fp:
            roc_area += (fp - prev_fp) * (tp + prev_tp) * 0.5
            prev_fp = fp
            prev_tp = tp

        if (rec - last_added_rec >= 0.015) or (rank % step_stride == 0 and rec >= last_added_rec + 0.008):
            pr_points.append({"recall": round(rec, 4), "precision": round(prec, 4)})
            last_added_rec = rec

    roc_area += (n_neg - prev_fp) * (n_pos + prev_tp) * 0.5
    roc_auc = roc_area / (n_pos * n_neg)
    if pr_points[-1]["recall"] < 1.0:
        pr_points.append({"recall": 1.0, "precision": round(n_pos / len(y_true), 4)})

    return round(roc_auc, 4), round(ap, 4), pr_points


def select_best_threshold(y_val: list[int], probs_val: list[float]) -> float:
    best_t, best_f1, steps = 0.135, -1.0, 187
    for k in range(steps):
        t = 0.02 + (0.95 - 0.02) * (k / (steps - 1))
        m = confusion_and_metrics(y_val, probs_val, t)
        if m["f1"] > best_f1:
            best_f1 = m["f1"]
            best_t = t
    return round(best_t, 3)


def compute_exact_shapley(
    model_id: str,
    model: Any,
    x: tuple[float, ...] | list[float],
    background: list[tuple[float, ...]],
) -> tuple[list[float], float, float]:
    """Exact 256-subset coalition Shapley values satisfying f(x) = base + sum(phi_j)."""
    n_bg = len(background)
    if model_id == "logistic_regression":
        x_terms = model.contrib_terms(x)
        bg_means = [
            sum(model.contrib_terms(r)[j] for r in background) / n_bg
            for j in range(N_FEATURES)
        ]
        base_bias = model._raw_bias
        v_vals = [
            base_bias + sum(x_terms[j] if m[j] else bg_means[j] for j in range(N_FEATURES))
            for m in ALL_MASKS
        ]
    else:
        bg_sample = background[:50] if n_bg > 50 else background
        n_b = len(bg_sample)
        inv_b = 1.0 / n_b
        v_vals = [0.0] * 256
        is_gb = model_id == "gradient_boosting"

        # Fast mutable row buffer updated per coalition mask
        row_buf = [0.0] * N_FEATURES
        for mask_idx, m in enumerate(ALL_MASKS):
            acc = 0.0
            for bg in bg_sample:
                for j in range(N_FEATURES):
                    row_buf[j] = x[j] if m[j] else bg[j]
                if is_gb:
                    s = model.base_score
                    lr = model.learning_rate
                    for tree in model.trees:
                        n = tree
                        while n[0] != -1:
                            n = n[2] if row_buf[n[0]] <= n[1] else n[3]
                        s += lr * n[1]
                    acc += s
                else:
                    s = 0.0
                    for tree in model.trees:
                        n = tree
                        while n[0] != -1:
                            n = n[2] if row_buf[n[0]] <= n[1] else n[3]
                        s += n[1]
                    acc += logit_from_prob(s / len(model.trees))
            v_vals[mask_idx] = acc * inv_b

    phi = [0.0] * N_FEATURES
    for i, transitions in enumerate(MASK_TRANSITIONS):
        vi = v_vals[i]
        for j, idx2, w in transitions:
            phi[j] += w * (v_vals[idx2] - vi)
    return phi, v_vals[0], v_vals[-1]


def validate_features(raw: Any) -> tuple[float, ...]:
    """Strictly validate incoming feature dict/list against the 8 defined attributes."""
    if isinstance(raw, dict):
        missing = [name for name in FEATURE_NAMES if name not in raw]
        if missing:
            raise ValueError(f"Missing required feature(s): {', '.join(missing)}")
        vals: list[float] = []
        for meta in FEATURE_META:
            name = meta["name"]
            v = raw[name]
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError(f"Feature '{name}' must be numeric")
            fv = float(v)
            if not math.isfinite(fv):
                raise ValueError(f"Feature '{name}' must be finite")
            if meta["type"] == "binary" and fv not in (0.0, 1.0):
                raise ValueError(f"Feature '{name}' must be 0 or 1")
            if name == "hour" and not (0.0 <= fv <= 23.0):
                raise ValueError("Feature 'hour' must be between 0 and 23")
            if fv < 0.0:
                raise ValueError(f"Feature '{name}' cannot be negative")
            vals.append(fv)
        return tuple(vals)
    elif isinstance(raw, (list, tuple)):
        if len(raw) != N_FEATURES:
            raise ValueError(f"Expected {N_FEATURES} features, received {len(raw)}")
        return validate_features({FEATURE_NAMES[i]: raw[i] for i in range(N_FEATURES)})
    else:
        raise ValueError("Features must be an object or array of 8 numeric values")


def features_to_dict(x: tuple[float, ...] | list[float]) -> dict[str, float]:
    out: dict[str, float] = {}
    for i, meta in enumerate(FEATURE_META):
        if meta["type"] in ("int", "binary"):
            out[meta["name"]] = int(round(x[i]))
        else:
            out[meta["name"]] = round(float(x[i]), 2)
    return out


class FraudEngine:
    """Complete live fraud detection and exact Shapley explanation service."""

    def __init__(self, n_rows: int = 40000, seed: int = 42) -> None:
        t0 = time.perf_counter()
        self.seed = seed
        self.n_rows = n_rows
        self._lock = threading.Lock()
        self.decisions: list[dict[str, Any]] = []

        X, y = generate_synthetic_data(n_rows=n_rows, seed=seed)
        self.total_frauds = sum(y)
        self.fraud_rate = self.total_frauds / n_rows

        (
            self.X_train, self.y_train,
            self.X_val, self.y_val,
            self.X_test, self.y_test,
            self.test_orig_idx,
        ) = stratified_split(X, y, seed=seed)

        self.background_100 = self.X_train[:100]
        self.background_50 = self.X_train[:50]

        thresholds = _compute_quantile_bins(self.X_train, n_bins=12)
        bin_cols = _prebin_matrix(self.X_train, thresholds)

        self.models: dict[str, Any] = {
            "logistic_regression": LogisticRegressionModel().fit(self.X_train, self.y_train),
            "random_forest": RandomForestModel(n_trees=18, max_depth=5, seed=seed).fit(
                self.X_train, self.y_train, thresholds=thresholds, bin_cols=bin_cols
            ),
            "gradient_boosting": GradientBoostingModel(
                n_estimators=44, learning_rate=0.14, max_depth=3, seed=seed
            ).fit(self.X_train, self.y_train, thresholds=thresholds, bin_cols=bin_cols),
        }

        self.val_probs: dict[str, list[float]] = {}
        self.test_probs: dict[str, list[float]] = {}
        self.thresholds: dict[str, float] = {}
        self.model_summaries: dict[str, dict[str, Any]] = {}
        self.global_importance: dict[str, list[dict[str, Any]]] = {}

        best_val_pr = -1.0
        self.selected_model = "gradient_boosting"

        for mid, model in self.models.items():
            vp = model.predict_proba(self.X_val)
            tp = model.predict_proba(self.X_test)
            self.val_probs[mid] = vp
            self.test_probs[mid] = tp

            val_roc, val_pr, _ = compute_roc_and_pr_auc(self.y_val, vp)
            test_roc, test_pr, pr_curve = compute_roc_and_pr_auc(self.y_test, tp)
            best_t = select_best_threshold(self.y_val, vp)
            self.thresholds[mid] = best_t

            cm = confusion_and_metrics(self.y_test, tp, best_t)
            threshold_grid = []
            for gt in [0.05, 0.10, 0.135, 0.20, best_t, 0.35, 0.50, 0.65]:
                threshold_grid.append(confusion_and_metrics(self.y_test, tp, gt))
            # Deduplicate & sort
            seen_t: set[float] = set()
            clean_grid = []
            for row in sorted(threshold_grid, key=lambda r: r["threshold"]):
                rt = round(row["threshold"], 3)
                if rt not in seen_t:
                    seen_t.add(rt)
                    row["threshold"] = rt
                    clean_grid.append(row)

            self.model_summaries[mid] = {
                "model_id": mid,
                "name": MODEL_LABELS[mid],
                "description": MODEL_DESCRIPTIONS[mid],
                "threshold": best_t,
                "val_roc_auc": val_roc,
                "val_pr_auc": val_pr,
                "roc_auc": test_roc,
                "pr_auc": test_pr,
                "precision": cm["precision"],
                "recall": cm["recall"],
                "f1": cm["f1"],
                "accuracy": cm["accuracy"],
                "confusion_matrix": {
                    "tn": cm["tn"],
                    "fp": cm["fp"],
                    "fn": cm["fn"],
                    "tp": cm["tp"],
                },
                "alerts": cm["alerts"],
                "frauds_caught": cm["frauds_caught"],
                "total_frauds": cm["total_frauds"],
                "pr_curve": pr_curve,
                "threshold_table": clean_grid,
            }

            if val_pr > best_val_pr:
                best_val_pr = val_pr
                self.selected_model = mid

        # Compute global feature importance (Mean |Shapley value|) over stratified test records
        for mid in self.models:
            sample_n = 120 if mid == "logistic_regression" else 20
            bg_n = 100 if mid == "logistic_regression" else 24
            self.global_importance[mid] = self._compute_global_importance(mid, sample_n, bg_n)

        # Build curated sample cases
        self.sample_cases = self._build_sample_cases()
        self.startup_seconds = round(time.perf_counter() - t0, 2)

    def _compute_global_importance(self, model_id: str, sample_n: int, bg_n: int) -> list[dict[str, Any]]:
        rng = random.Random(101)
        pos = [i for i, label in enumerate(self.y_test) if label == 1]
        neg = [i for i, label in enumerate(self.y_test) if label == 0]
        n_pos_pick = min(len(pos), max(4, int(round(sample_n * 0.25))))
        n_neg_pick = sample_n - n_pos_pick
        chosen = rng.sample(pos, n_pos_pick) + rng.sample(neg, n_neg_pick)

        bg = self.background_100 if model_id == "logistic_regression" else self.background_50[:bg_n]
        model = self.models[model_id]
        abs_sums = [0.0] * N_FEATURES
        for idx in chosen:
            phi, _, _ = compute_exact_shapley(model_id, model, self.X_test[idx], bg)
            for j in range(N_FEATURES):
                abs_sums[j] += abs(phi[j])

        items = []
        for j, meta in enumerate(FEATURE_META):
            items.append({
                "feature": meta["name"],
                "label": meta["label"],
                "mean_abs_shap": round(abs_sums[j] / len(chosen), 4),
            })
        items.sort(key=lambda d: d["mean_abs_shap"], reverse=True)
        return items

    def _build_sample_cases(self) -> list[dict[str, Any]]:
        mid = self.selected_model
        probs = self.test_probs[mid]
        thresh = self.thresholds[mid]

        # Highest-risk actual fraud from test set
        fraud_indices = [i for i, yt in enumerate(self.y_test) if yt == 1]
        top_fraud_idx = max(fraud_indices, key=lambda i: probs[i])

        # Median genuine record (low risk)
        genuine_indices = sorted(
            [i for i, yt in enumerate(self.y_test) if yt == 0],
            key=lambda i: probs[i],
        )
        median_low_idx = genuine_indices[len(genuine_indices) // 2]

        # False alarm near top of genuine scores
        fp_indices = [i for i in genuine_indices if probs[i] >= thresh]
        fp_idx = fp_indices[-1] if fp_indices else genuine_indices[-1]

        return [
            {
                "id": "fig_7_3_flagged",
                "title": "Report Fig. 7.3 Flagged Case",
                "subtitle": "High-distance night-time foreign spend with 3.2x usual ratio",
                "tag": "Report Benchmark",
                "txn_id": "RPT-0703",
                "expected_label": 1,
                "features": {
                    "amount": 11768.93,
                    "hour": 1,
                    "dist_home_km": 113.22,
                    "txn_last_24h": 4,
                    "amt_to_avg": 3.20,
                    "new_device": 0,
                    "foreign": 1,
                    "account_age_days": 173,
                },
            },
            {
                "id": "test_high_risk_fraud",
                "title": "Test Set High-Risk Fraud",
                "subtitle": "Top-scoring confirmed fraud record from the 12,000 test split",
                "tag": "Actual Fraud",
                "txn_id": f"TXN-{10000 + self.test_orig_idx[top_fraud_idx]}",
                "expected_label": 1,
                "features": features_to_dict(self.X_test[top_fraud_idx]),
            },
            {
                "id": "test_false_alarm",
                "title": "False Alarm Example",
                "subtitle": "Genuine transaction that crossed the alert threshold",
                "tag": "False Positive",
                "txn_id": f"TXN-{10000 + self.test_orig_idx[fp_idx]}",
                "expected_label": 0,
                "features": features_to_dict(self.X_test[fp_idx]),
            },
            {
                "id": "test_low_risk_median",
                "title": "Median Low-Risk Genuine",
                "subtitle": "Typical genuine transaction near the median risk score (Fig. 7.6)",
                "tag": "Genuine Baseline",
                "txn_id": f"TXN-{10000 + self.test_orig_idx[median_low_idx]}",
                "expected_label": 0,
                "features": features_to_dict(self.X_test[median_low_idx]),
            },
            {
                "id": "account_takeover_pattern",
                "title": "Account Takeover Pattern",
                "subtitle": "Unseen device, international purchase, young account at 2 AM",
                "tag": "Scenario",
                "txn_id": "SCN-ATO-01",
                "expected_label": 1,
                "features": {
                    "amount": 8950.0,
                    "hour": 2,
                    "dist_home_km": 168.4,
                    "txn_last_24h": 6,
                    "amt_to_avg": 4.15,
                    "new_device": 1,
                    "foreign": 1,
                    "account_age_days": 42,
                },
            },
        ]

    def get_overview(self) -> dict[str, Any]:
        return {
            "dataset": {
                "total": self.n_rows,
                "frauds": self.total_frauds,
                "fraud_rate": round(self.fraud_rate, 5),
                "train_size": len(self.X_train),
                "val_size": len(self.X_val),
                "test_size": len(self.X_test),
                "test_frauds": sum(self.y_test),
                "seed": self.seed,
                "n_features": N_FEATURES,
                "subsets": len(ALL_MASKS),
                "startup_seconds": self.startup_seconds,
            },
            "features": FEATURE_META,
            "selected_model": self.selected_model,
            "models": [self.model_summaries[mid] for mid in ("logistic_regression", "random_forest", "gradient_boosting")],
            "global_importance": self.global_importance,
            "offline_reference": OFFLINE_REPORT_REFERENCE,
        }

    def get_threshold_metrics(self, model_id: str | None, threshold: float) -> dict[str, Any]:
        mid = model_id if model_id in self.models else self.selected_model
        t = clamp(float(threshold), 0.01, 0.99)
        metrics = confusion_and_metrics(self.y_test, self.test_probs[mid], t)
        val_metrics = confusion_and_metrics(self.y_val, self.val_probs[mid], t)
        return {
            "model_id": mid,
            "model_name": MODEL_LABELS[mid],
            "optimal_threshold": self.thresholds[mid],
            "test": metrics,
            "validation": val_metrics,
        }

    def score_transaction(self, raw_features: Any, model_id: str | None = None) -> dict[str, Any]:
        mid = model_id if model_id in self.models else self.selected_model
        x = validate_features(raw_features)
        model = self.models[mid]
        bg = self.background_100 if mid == "logistic_regression" else self.background_50

        t0 = time.perf_counter()
        phi, base_val, out_val = compute_exact_shapley(mid, model, x, bg)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        score = sigmoid(out_val)
        threshold = self.thresholds[mid]
        flagged = score >= threshold
        additivity_err = abs((base_val + sum(phi)) - out_val)

        # Counterfactual: set new_device=0 and foreign=0
        cf_list = list(x)
        cf_list[FEATURE_INDEX["new_device"]] = 0.0
        cf_list[FEATURE_INDEX["foreign"]] = 0.0
        cf_log_odds = model.predict_log_odds_one(cf_list)
        cf_score = sigmoid(cf_log_odds)

        attributions = []
        for j, meta in enumerate(FEATURE_META):
            attributions.append({
                "feature": meta["name"],
                "label": meta["label"],
                "unit": meta["unit"],
                "value": int(round(x[j])) if meta["type"] in ("int", "binary") else round(float(x[j]), 2),
                "phi": round(phi[j], 4),
                "abs_phi": round(abs(phi[j]), 4),
                "direction": "increases_risk" if phi[j] >= 0 else "decreases_risk",
            })
        attributions.sort(key=lambda d: d["abs_phi"], reverse=True)

        return {
            "model_id": mid,
            "model_name": MODEL_LABELS[mid],
            "features": features_to_dict(x),
            "score": round(score, 4),
            "threshold": threshold,
            "flagged": flagged,
            "base_log_odds": round(base_val, 4),
            "output_log_odds": round(out_val, 4),
            "sum_phi": round(sum(phi), 4),
            "additivity_error": float(f"{additivity_err:.2e}"),
            "subsets_evaluated": len(ALL_MASKS),
            "background_size": len(bg),
            "latency_ms": elapsed_ms,
            "attributions": attributions,
            "counterfactual": {
                "label": "Setting new_device = 0 and foreign = 0",
                "original_score": round(score, 4),
                "modified_score": round(cf_score, 4),
                "delta": round(cf_score - score, 4),
                "still_flagged": cf_score >= threshold,
                "changed": (x[FEATURE_INDEX["new_device"]] != 0.0 or x[FEATURE_INDEX["foreign"]] != 0.0),
            },
        }

    def list_transactions(
        self,
        model_id: str | None = None,
        filter_mode: str = "all",
        search: str = "",
        limit: int = 40,
        offset: int = 0,
    ) -> dict[str, Any]:
        mid = model_id if model_id in self.models else self.selected_model
        probs = self.test_probs[mid]
        thresh = self.thresholds[mid]
        q = search.strip().lower()
        limit = int(clamp(limit, 5, 100))
        offset = max(0, int(offset))

        matched: list[tuple[int, float, int, bool]] = []
        for i, p in enumerate(probs):
            yt = self.y_test[i]
            flagged = p >= thresh
            if filter_mode == "flagged" and not flagged:
                continue
            if filter_mode == "fraud" and yt != 1:
                continue
            if filter_mode == "false_alarm" and not (flagged and yt == 0):
                continue
            if filter_mode == "missed" and not ((not flagged) and yt == 1):
                continue
            if filter_mode == "genuine" and yt != 0:
                continue

            txn_id = f"TXN-{10000 + self.test_orig_idx[i]}"
            if q and q not in txn_id.lower():
                continue
            matched.append((i, p, yt, flagged))

        # Sort highest risk first so analysts inspect priority alerts immediately
        matched.sort(key=lambda item: item[1], reverse=True)
        total = len(matched)
        page = matched[offset : offset + limit]

        rows = []
        for i, p, yt, flagged in page:
            if flagged and yt == 1:
                outcome = "true_positive"
            elif flagged and yt == 0:
                outcome = "false_positive"
            elif (not flagged) and yt == 1:
                outcome = "false_negative"
            else:
                outcome = "true_negative"

            rows.append({
                "txn_id": f"TXN-{10000 + self.test_orig_idx[i]}",
                "score": round(p, 4),
                "flagged": flagged,
                "is_fraud": yt,
                "outcome": outcome,
                "features": features_to_dict(self.X_test[i]),
            })

        return {
            "model_id": mid,
            "threshold": thresh,
            "filter": filter_mode,
            "total": total,
            "offset": offset,
            "limit": limit,
            "rows": rows,
        }

    def run_test_suite(self) -> dict[str, Any]:
        """Execute all 5 verification test cases from Chapter 6, Table 6.1."""
        results: list[dict[str, Any]] = []
        mid = self.selected_model
        model = self.models[mid]
        bg = self.background_100 if mid == "logistic_regression" else self.background_50
        thresh = self.thresholds[mid]

        # Test 1: Stratified test split
        test_frauds = sum(self.y_test)
        test_rate = test_frauds / len(self.y_test)
        t1_pass = 0.008 <= test_rate <= 0.03
        results.append({
            "id": 1,
            "name": "Stratified test split",
            "expected": "Fraud rate near ~1.5%–2.0% matching full dataset",
            "actual": f"{test_frauds} of {len(self.y_test):,} ({test_rate * 100:.2f}%)",
            "status": "pass" if t1_pass else "fail",
            "report_actual": "181 of 12,000 (1.51%)",
        })

        # Pick highest-scoring actual fraud record from test set
        fraud_indices = [i for i, yt in enumerate(self.y_test) if yt == 1]
        top_idx = max(fraud_indices, key=lambda i: self.test_probs[mid][i])
        top_x = self.X_test[top_idx]

        # Test 2: Additivity of Shapley values
        phi1, base1, out1 = compute_exact_shapley(mid, model, top_x, bg)
        add_err = abs((base1 + sum(phi1)) - out1)
        results.append({
            "id": 2,
            "name": "Additivity of Shapley values",
            "expected": "Base + sum(phi) equals model log-odds output (< 1e-10)",
            "actual": f"Error {add_err:.2e} (base {base1:.4f} + sum {sum(phi1):.4f} = {out1:.4f})",
            "status": "pass" if add_err < 1e-10 else "fail",
            "report_actual": "Error 4.4e-16",
        })

        # Test 3: Repeatability of explanation
        phi2, _, _ = compute_exact_shapley(mid, model, top_x, bg)
        max_diff = max(abs(a - b) for a, b in zip(phi1, phi2))
        results.append({
            "id": 3,
            "name": "Repeat explanation of same input",
            "expected": "Identical Shapley values across repeated calls",
            "actual": f"Maximum difference {max_diff:.1f}",
            "status": "pass" if max_diff == 0.0 else "fail",
            "report_actual": "Maximum difference 0",
        })

        # Test 4: High-risk fraud record from test set
        top_score = sigmoid(out1)
        results.append({
            "id": 4,
            "name": "High-risk fraud record from test set",
            "expected": "Score strictly above tuned decision threshold",
            "actual": f"Score {top_score:.4f}, threshold {thresh:.3f}",
            "status": "pass" if top_score >= thresh else "fail",
            "report_actual": "Score 0.944, threshold 0.135",
        })

        # Test 5: Input validation rejects incomplete payload (5 features)
        raised_msg = ""
        passed_t5 = False
        try:
            validate_features({k: 1.0 for k in FEATURE_NAMES[:5]})
        except ValueError as exc:
            passed_t5 = True
            raised_msg = f"ValueError: {exc}"
        results.append({
            "id": 5,
            "name": "Input with only five features",
            "expected": "Input rejected with ValueError",
            "actual": raised_msg if passed_t5 else "Accepted erroneously",
            "status": "pass" if passed_t5 else "fail",
            "report_actual": "ValueError raised",
        })

        return {
            "model_id": mid,
            "model_name": MODEL_LABELS[mid],
            "ran_at": datetime.now(timezone.utc).isoformat(),
            "passed": sum(1 for r in results if r["status"] == "pass"),
            "total": len(results),
            "tests": results,
        }

    def record_decision(self, payload: dict[str, Any]) -> dict[str, Any]:
        decision = str(payload.get("decision", "")).strip()
        if decision not in ALLOWED_DECISIONS:
            raise ValueError("Decision must be 'confirm_fraud', 'false_alarm', or 'escalate'")

        txn_id = str(payload.get("txn_id", "MANUAL")).strip()[:40] or "MANUAL"
        model_id = str(payload.get("model_id", self.selected_model))
        if model_id not in self.models:
            model_id = self.selected_model

        features = validate_features(payload.get("features"))
        note = str(payload.get("note", "")).strip()[:500]
        score = payload.get("score")
        if not isinstance(score, (int, float)) or not math.isfinite(score):
            score = self.models[model_id].predict_proba_one(features)
        threshold = self.thresholds[model_id]

        record = {
            "id": str(uuid.uuid4())[:8].upper(),
            "txn_id": txn_id,
            "model_id": model_id,
            "model_name": MODEL_LABELS[model_id],
            "score": round(float(score), 4),
            "threshold": threshold,
            "flagged": float(score) >= threshold,
            "decision": decision,
            "note": note,
            "features": features_to_dict(features),
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self.decisions.insert(0, record)
        return record

    def list_decisions(self) -> dict[str, Any]:
        with self._lock:
            items = list(self.decisions)
        counts = {
            "total": len(items),
            "confirm_fraud": sum(1 for d in items if d["decision"] == "confirm_fraud"),
            "false_alarm": sum(1 for d in items if d["decision"] == "false_alarm"),
            "escalate": sum(1 for d in items if d["decision"] == "escalate"),
        }
        return {"counts": counts, "decisions": items}
