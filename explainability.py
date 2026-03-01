"""SHAP explainability helpers for behavioural models."""

import joblib
import pandas as pd
import shap
import numpy as np


def load_model(path="xgboost_model.pkl"):
    return joblib.load(path)


def compute_shap_global(model, X_sample: pd.DataFrame, nsamples=100):
    """Return global mean(|SHAP|) importance as a DataFrame."""
    # use TreeExplainer for tree-based models for speed
    try:
        explainer = shap.TreeExplainer(model)
    except Exception:
        explainer = shap.Explainer(model)
    sample = X_sample.sample(min(len(X_sample), nsamples))
    shap_values = explainer(sample)
    mean_abs = pd.DataFrame({
        'feature': sample.columns,
        'mean_abs_shap': np.mean(np.abs(shap_values.values), axis=0)
    })
    mean_abs = mean_abs.sort_values('mean_abs_shap', ascending=False)
    return mean_abs


def per_trader_shap_summary(model, X: pd.DataFrame, df: pd.DataFrame, trader_id):
    """Aggregate SHAP values for a given trader and return top features.

    X is the feature matrix (scaled if required), df is the original engineered DataFrame with `trader_id`.
    """
    try:
        explainer = shap.TreeExplainer(model)
    except Exception:
        explainer = shap.Explainer(model)
    trader_idx = df[df['trader_id'] == trader_id].index
    if len(trader_idx) == 0:
        return pd.DataFrame()
    X_trader = X.loc[X.index.intersection(trader_idx)]
    sv = explainer(X_trader)
    # aggregate mean SHAP per feature
    mean_abs = pd.DataFrame({
        'feature': X_trader.columns,
        'mean_abs_shap': np.mean(np.abs(sv.values), axis=0)
    }).sort_values('mean_abs_shap', ascending=False)
    return mean_abs
