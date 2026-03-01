"""Behavioural forecasting utilities using an LSTM sequence model.

This module provides training and prediction helpers for forecasting
future rolling drift (TSI-related) using an LSTM. If TensorFlow is
not available the functions will raise a clear error.
"""
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

MODEL_PATH = 'lstm_model.h5'
SCALER_PATH = 'lstm_scaler.pkl'


def _ensure_tf():
    try:
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import LSTM, Dense
        return Sequential, LSTM, Dense
    except Exception as e:
        raise RuntimeError('TensorFlow (keras) is required for LSTM forecasting: ' + str(e))


def build_and_train_lstm(df: pd.DataFrame, target_col='rolling_drift_score', seq_len=20, epochs=3, batch_size=64, model_path=MODEL_PATH, scaler_path=SCALER_PATH):
    """Train a simple LSTM on sequences of the target column across traders.

    This concatenates trader series to produce more training samples. Saves model and scaler.
    """
    Sequential, LSTM, Dense = _ensure_tf()

    series = df.groupby('trader_id')[target_col].apply(lambda s: s.dropna().values)
    all_vals = np.concatenate([s for s in series if len(s) > 0])
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_all = scaler.fit_transform(all_vals.reshape(-1, 1)).flatten()

    # build sliding windows across concatenated series
    X, y = [], []
    cursor = 0
    for s in series:
        s = np.array(s)
        if len(s) <= seq_len:
            cursor += len(s)
            continue
        scaled = scaler.transform(s.reshape(-1, 1)).flatten()
        for i in range(len(scaled) - seq_len):
            X.append(scaled[i:i+seq_len])
            y.append(scaled[i+seq_len])
        cursor += len(s)

    if not X:
        raise ValueError('Not enough sequential data to train LSTM')

    X = np.array(X).reshape(-1, seq_len, 1)
    y = np.array(y).reshape(-1, 1)

    model = Sequential()
    model.add(LSTM(64, input_shape=(seq_len, 1), return_sequences=False))
    model.add(Dense(32, activation='relu'))
    model.add(Dense(1, activation='linear'))
    model.compile(optimizer='adam', loss='mse')

    model.fit(X, y, epochs=epochs, batch_size=batch_size, verbose=1)

    # save model and scaler
    model.save(model_path)
    joblib.dump(scaler, scaler_path)
    return model_path, scaler_path


def predict_next_n(trader_df: pd.DataFrame, n_steps=5, seq_len=20, model_path=MODEL_PATH, scaler_path=SCALER_PATH):
    """Predict next n_steps of the target series for a single trader.

    Returns a numpy array of predicted (denormalized) values.
    """
    # load scaler and model
    if not os.path.exists(scaler_path) or not os.path.exists(model_path):
        raise FileNotFoundError('LSTM model or scaler not found; run build_and_train_lstm first')

    Sequential, LSTM, Dense = _ensure_tf()
    from tensorflow.keras.models import load_model

    scaler = joblib.load(scaler_path)
    # avoid deserialization issues for metrics by loading without compiling
    model = load_model(model_path, compile=False)

    series = trader_df['rolling_drift_score'].dropna().values
    if len(series) < seq_len:
        # pad with last value
        pad_val = series[-1] if len(series) else 0.0
        series = np.concatenate([np.full(seq_len - len(series), pad_val), series])

    scaled = scaler.transform(series.reshape(-1, 1)).flatten()
    window = list(scaled[-seq_len:])
    preds = []
    for _ in range(n_steps):
        x = np.array(window[-seq_len:]).reshape(1, seq_len, 1)
        p = float(model.predict(x, verbose=0).flatten()[0])
        preds.append(p)
        window.append(p)

    preds = np.array(preds).reshape(-1, 1)
    denorm = scaler.inverse_transform(preds).flatten()
    return denorm


def predicted_tsi_from_drift(predicted_drift: np.ndarray, df_reference: pd.DataFrame):
    """Convert predicted rolling_drift_score to TSI using global min/max from reference df."""
    gmin = df_reference['rolling_drift_score'].min()
    gmax = df_reference['rolling_drift_score'].max()
    if pd.isna(gmin) or pd.isna(gmax) or gmax == gmin:
        return np.clip(100 - predicted_drift, 0, 100)
    tsi = 100 - ((predicted_drift - gmin) / (gmax - gmin)) * 100
    return np.clip(tsi, 0, 100)


def capital_at_risk_estimate(trader_df: pd.DataFrame, predicted_tsi: np.ndarray, n_steps: int):
    """Estimate capital at risk over next n_steps based on predicted TSI.

    Simple heuristic: scale expected loss by (1 - TSI/100) and number of trades.
    Use average absolute loss per losing trade as base exposure.
    """
    losing = trader_df[trader_df['pnl'] < 0]['pnl'].abs()
    if len(losing) == 0:
        avg_loss = trader_df['pnl'].abs().mean() if len(trader_df) else 0.0
    else:
        avg_loss = losing.mean()

    mean_tsi = float(np.mean(predicted_tsi))
    expected_loss_multiplier = max(0.0, 1.0 - mean_tsi / 100.0)
    estimated_loss = avg_loss * expected_loss_multiplier * n_steps
    return float(estimated_loss)
