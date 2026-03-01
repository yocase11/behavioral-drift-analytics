import pandas as pd
import behavioural_forecasting as bf

def main():
    try:
        df = pd.read_csv('engineered_trades.csv')
    except Exception as e:
        print('Could not read engineered_trades.csv:', e)
        return

    if 'trader_id' not in df.columns:
        print('engineered_trades.csv missing trader_id column')
        return

    trader_id = int(df['trader_id'].unique()[0])
    trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number')
    print(f'Using trader_id={trader_id}, {len(trader_df)} trades')

    try:
        preds = bf.predict_next_n(trader_df, n_steps=5, seq_len=20)
        tsi = bf.predicted_tsi_from_drift(preds, df)
        car = bf.capital_at_risk_estimate(trader_df, tsi, n_steps=5)
        print('Predicted drift (next 5):', preds)
        print('Predicted TSI (next 5):', tsi)
        print('Estimated capital at risk (next 5 trades):', car)
    except Exception as e:
        print('Forecast failed:', e)

if __name__ == '__main__':
    main()
