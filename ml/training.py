"""Chronological ML training pipeline with zero future-data leakage."""
import json
import logging
import time
from datetime import datetime, timezone
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    log_loss,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from config import (
    DELIVERIES_PARQUET,
    MATCHES_PARQUET,
    MODEL_METADATA_DIR,
    PLAYER_MATCH_STATS_PARQUET,
    RANDOM_SEED,
    TRAINED_MODELS_DIR,
)

logger = logging.getLogger(__name__)


def build_player_runs_dataset(pms_df: pd.DataFrame) -> pd.DataFrame:
    """Build strictly chronological rolling features for player runs prediction."""
    df = pms_df[pms_df["balls_faced"] > 0].sort_values(["player_id", "match_date", "match_id"]).copy()
    # Prior-only rolling features (shifted by 1 so current match is never leaked)
    df["prev_avg_runs"] = (
        df.groupby("player_id")["runs_scored"]
        .transform(lambda s: s.shift(1).expanding().mean())
    )
    df["prev_recent_5_runs"] = (
        df.groupby("player_id")["runs_scored"]
        .transform(lambda s: s.shift(1).rolling(5, min_periods=1).mean())
    )
    df["prev_sr"] = (
        df.groupby("player_id")
        .apply(lambda g: (g["runs_scored"].shift(1).expanding().sum() / g["balls_faced"].shift(1).expanding().sum().replace(0, np.nan)) * 100.0)
        .reset_index(level=0, drop=True)
    )
    df["prev_matches"] = df.groupby("player_id").cumcount()
    df = df.dropna(subset=["prev_avg_runs", "prev_recent_5_runs"]).copy()
    return df


def build_in_match_win_dataset(deliveries_df: pd.DataFrame, matches_df: pd.DataFrame) -> pd.DataFrame:
    """Build second-innings chasing win probability dataset at over-end checkpoints."""
    chase = deliveries_df[deliveries_df["innings_number"] == 2].copy()
    inn1 = (
        deliveries_df[deliveries_df["innings_number"] == 1]
        .groupby("match_id", as_index=False)["runs_total"]
        .sum()
        .rename(columns={"runs_total": "inn1_runs"})
    )
    inn1["target"] = inn1["inn1_runs"] + 1

    chase = chase.merge(inn1[["match_id", "target"]], on="match_id", how="inner")
    chase = chase.merge(
        matches_df[["match_id", "match_date", "winner"]].drop(columns=["match_date"]),
        on="match_id",
        how="inner",
    )
    chase = chase[chase["winner"].notna() & (chase["winner"] != "No Result")].copy()
    chase["chasing_won"] = (chase["batting_team"] == chase["winner"]).astype(int)

    chase = chase.sort_values(["match_date", "match_id", "over_number", "ball_number"])
    chase["cum_runs"] = chase.groupby("match_id")["runs_total"].cumsum()
    chase["cum_wickets"] = chase.groupby("match_id")["is_wicket"].cumsum()

    # Sample at end of each over to keep dataset clean and fast
    over_ends = chase.groupby(["match_id", "over_number"], as_index=False).last()
    over_ends["balls_remaining"] = np.clip(120 - over_ends["legal_ball_number"], 1, 120)
    over_ends["runs_remaining"] = np.maximum(over_ends["target"] - over_ends["cum_runs"], 0)
    over_ends["wickets_remaining"] = np.clip(10 - over_ends["cum_wickets"], 0, 10)
    over_ends["crr"] = (over_ends["cum_runs"] * 6.0) / np.maximum(over_ends["legal_ball_number"], 1)
    over_ends["rrr"] = (over_ends["runs_remaining"] * 6.0) / over_ends["balls_remaining"]
    return over_ends


def chronological_split(df: pd.DataFrame, date_col: str = "match_date") -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split DataFrame 70/15/15 chronologically by match_id/date without match overlap."""
    match_dates = df[["match_id", date_col]].drop_duplicates().sort_values([date_col, "match_id"])
    n = len(match_dates)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)
    train_ids = set(match_dates.iloc[:train_end]["match_id"])
    val_ids = set(match_dates.iloc[train_end:val_end]["match_id"])
    test_ids = set(match_dates.iloc[val_end:]["match_id"])

    return (
        df[df["match_id"].isin(train_ids)].copy(),
        df[df["match_id"].isin(val_ids)].copy(),
        df[df["match_id"].isin(test_ids)].copy(),
    )


def train_all_models() -> Dict:
    """Train regression and classification models and save artifacts + metrics."""
    pms_df = pd.read_parquet(PLAYER_MATCH_STATS_PARQUET)
    matches_df = pd.read_parquet(MATCHES_PARQUET)
    deliveries_df = pd.read_parquet(DELIVERIES_PARQUET)

    # 1. Regression: Player Runs Prediction
    reg_df = build_player_runs_dataset(pms_df)
    reg_train, reg_val, reg_test = chronological_split(reg_df)

    reg_features = ["prev_avg_runs", "prev_recent_5_runs", "prev_sr", "prev_matches"]
    X_train_r, y_train_r = reg_train[reg_features], reg_train["runs_scored"]
    X_test_r, y_test_r = reg_test[reg_features], reg_test["runs_scored"]

    reg_models = {
        "Simple Linear Regression": (["prev_recent_5_runs"], LinearRegression()),
        "Multiple Linear Regression": (reg_features, LinearRegression()),
        "Ridge Regression": (reg_features, Ridge(alpha=10.0, random_state=RANDOM_SEED)),
        "Lasso Regression": (reg_features, Lasso(alpha=0.5, random_state=RANDOM_SEED)),
    }

    reg_results: List[Dict] = []
    for name, (feats, est) in reg_models.items():
        t0 = time.time()
        pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler()), ("model", est)])
        pipe.fit(X_train_r[feats], y_train_r)
        preds = pipe.predict(X_test_r[feats])
        mae = float(mean_absolute_error(y_test_r, preds))
        mse = float(mean_squared_error(y_test_r, preds))
        rmse = float(np.sqrt(mse))
        r2 = float(r2_score(y_test_r, preds))
        elapsed = round(time.time() - t0, 3)

        fname = name.lower().replace(" ", "_") + ".joblib"
        joblib.dump({"pipeline": pipe, "features": feats}, TRAINED_MODELS_DIR / fname)
        reg_results.append(
            {
                "model_name": name,
                "task": "Player Runs Regression",
                "train_size": int(len(X_train_r)),
                "test_size": int(len(X_test_r)),
                "train_time_s": elapsed,
                "MAE": round(mae, 3),
                "RMSE": round(rmse, 3),
                "R2": round(r2, 4),
                "artifact": fname,
            }
        )

    # 2. Classification: In-Match Chasing Win Probability
    clf_df = build_in_match_win_dataset(deliveries_df, matches_df)
    clf_train, clf_val, clf_test = chronological_split(clf_df)
    clf_features = ["runs_remaining", "balls_remaining", "wickets_remaining", "crr", "rrr"]

    X_train_c, y_train_c = clf_train[clf_features], clf_train["chasing_won"]
    X_test_c, y_test_c = clf_test[clf_features], clf_test["chasing_won"]

    clf_models = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=RANDOM_SEED),
        "Decision Tree Classifier": DecisionTreeClassifier(max_depth=5, min_samples_leaf=25, random_state=RANDOM_SEED),
    }

    clf_results: List[Dict] = []
    for name, est in clf_models.items():
        t0 = time.time()
        pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler()), ("model", est)])
        pipe.fit(X_train_c, y_train_c)
        preds = pipe.predict(X_test_c)
        probs = pipe.predict_proba(X_test_c)[:, 1]
        elapsed = round(time.time() - t0, 3)

        fname = name.lower().replace(" ", "_") + ".joblib"
        joblib.dump({"pipeline": pipe, "features": clf_features}, TRAINED_MODELS_DIR / fname)
        clf_results.append(
            {
                "model_name": name,
                "task": "Chasing Win Probability",
                "train_size": int(len(X_train_c)),
                "test_size": int(len(X_test_c)),
                "train_time_s": elapsed,
                "Accuracy": round(float(accuracy_score(y_test_c, preds)), 4),
                "Precision": round(float(precision_score(y_test_c, preds, zero_division=0)), 4),
                "Recall": round(float(recall_score(y_test_c, preds, zero_division=0)), 4),
                "F1": round(float(f1_score(y_test_c, preds, zero_division=0)), 4),
                "ROC_AUC": round(float(roc_auc_score(y_test_c, probs)), 4),
                "LogLoss": round(float(log_loss(y_test_c, probs)), 4),
                "Brier": round(float(brier_score_loss(y_test_c, probs)), 4),
                "artifact": fname,
            }
        )

    summary = {
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "regression_models": reg_results,
        "classification_models": clf_results,
    }
    with open(MODEL_METADATA_DIR / "evaluation_results.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary
