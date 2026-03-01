import pandas as pd
from behavioural_forecasting import build_and_train_lstm

def main():
    try:
        df = pd.read_csv('engineered_trades.csv')
    except Exception as e:
        print('Error reading engineered_trades.csv:', e)
        return

    print('Data rows:', len(df))
    try:
        model_path, scaler_path = build_and_train_lstm(df, target_col='rolling_drift_score', seq_len=20, epochs=5, batch_size=32)
        print('Training complete. Model saved to', model_path)
    except Exception as e:
        print('Training failed:', e)

if __name__ == '__main__':
    main()
