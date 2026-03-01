"""Model training pipeline for behavioural drift detection."""

import pandas as pd
from data_simulation import simulate_trades
from feature_engineering import add_engineered_features
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import xgboost as xgb


def train_models(df: pd.DataFrame):
    """Train and return baseline, random forest, and xgboost models."""
    # time-aware split: use earlier trade_numbers for training and later for testing
    max_trade = int(df['trade_number'].max())
    cutoff = int(max_trade * 0.8)
    train_df = df[df['trade_number'] <= cutoff].copy()
    test_df = df[df['trade_number'] > cutoff].copy()

    y_train = train_df['irrational_trade_flag']
    y_test = test_df['irrational_trade_flag']

    # drop identifiers and non-numeric columns
    drop_cols = ['trader_id', 'irrational_trade_flag', 'phase'] if 'phase' in df.columns else ['trader_id', 'irrational_trade_flag']
    X_train = train_df.drop(columns=drop_cols)
    X_test = test_df.drop(columns=drop_cols)

    # scale numeric features
    scaler = StandardScaler()
    X_train_scaled = pd.DataFrame(scaler.fit_transform(X_train), columns=X_train.columns, index=X_train.index)
    X_test_scaled = pd.DataFrame(scaler.transform(X_test), columns=X_test.columns, index=X_test.index)

    # handle class imbalance
    pos = y_train.sum()
    neg = len(y_train) - pos
    scale_pos_weight = (neg / (pos + 1e-6)) if pos > 0 else 1.0

    lr = LogisticRegression(max_iter=1000, class_weight='balanced')
    rf = RandomForestClassifier(n_estimators=100, class_weight='balanced')
    xg = xgb.XGBClassifier(scale_pos_weight=scale_pos_weight, use_label_encoder=False, eval_metric='logloss')

    lr.fit(X_train_scaled, y_train)
    rf.fit(X_train_scaled, y_train)
    xg.fit(X_train_scaled, y_train)

    # return models, scaled test set, scaler, and feature columns for later use
    return lr, rf, xg, X_test_scaled, y_test, scaler, X_train.columns.tolist()


def main():
    # if the engineered data does not exist, run full pipeline
    try:
        df = pd.read_csv("engineered_trades.csv")
        print("Loaded existing engineered dataset")
    except FileNotFoundError:
        print("No engineered dataset found; generating from scratch")
        raw = simulate_trades()
        raw.to_csv("simulated_trades.csv", index=False)
        df = add_engineered_features(raw)
        df.to_csv("engineered_trades.csv", index=False)
        print(f"Produced engineered dataset with {len(df)} rows")

    lr, rf, xg, X_test, y_test, scaler, feature_cols = train_models(df)

    # evaluate and print metrics
    from evaluation_metrics import evaluate
    for name, model in [('LogisticRegression', lr), ('RandomForest', rf), ('XGBoost', xg)]:
        scores = evaluate(model, X_test, y_test)
        print(f"{name}: {scores}")

    # save models and scaler
    import joblib
    joblib.dump(xg, "xgboost_model.pkl")
    joblib.dump(scaler, "scaler.pkl")
    joblib.dump(feature_cols, "feature_columns.pkl")  # save feature names
    print("Saved XGBoost model to xgboost_model.pkl and scaler to scaler.pkl")


if __name__ == "__main__":
    main()
