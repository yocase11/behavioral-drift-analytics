"""Feature engineering for behavioural drift metrics."""

import pandas as pd


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add behavioural indices to the DataFrame.

    Adds:
    - loss_chasing_index
    - risk_escalation_score
    - impulsivity_index
    - volatility_reactivity_score
    - behavioural_entropy
    - behavioural_drift_score (standardized)
    - rolling_drift_score (rolling mean per trader)
    - risk_entropy (rolling entropy of risk_level_score)
    """
    # loss-chasing: recent loss streak multiplied by leverage
    df['loss_chasing_index'] = df['loss_streak'] * df['leverage_ratio']

    # risk escalation: positive leverage escalation scaled by risk level
    df['risk_escalation_score'] = (
        df['leverage_escalation_rate'].clip(lower=0)
    ) * df['risk_level_score']

    # impulsivity: short time intervals imply high impulsivity
    df['impulsivity_index'] = 1 / (1 + df['time_between_trades'])

    # volatility reactivity: volatility times leverage intensity
    df['volatility_reactivity_score'] = df['market_volatility'] * df['leverage_ratio']

    # behavioural entropy: simply mirror the risk entropy value
    df['behavioural_entropy'] = df['risk_entropy']

    # ---- cognitive bias metrics ----
    # loss aversion: ratio of absolute losses to gains over last N trades
    def calc_loss_aversion(group, window=10):
        out = []
        for i in range(len(group)):
            recent = group.iloc[max(0, i - window + 1): i + 1]
            losses = recent[recent['pnl'] < 0]['pnl'].abs().sum()
            gains = recent[recent['pnl'] > 0]['pnl'].sum()
            out.append(losses / (gains + 1e-6))
        return pd.Series(out, index=group.index)
    df['loss_aversion'] = df.groupby('trader_id').apply(lambda g: calc_loss_aversion(g)).reset_index(level=0, drop=True)

    # overconfidence: tendency to increase trade size after wins
    def calc_overconfidence(group, window=5):
        out = []
        prev_size = None
        for _, row in group.iterrows():
            if prev_size is None:
                out.append(0)
            else:
                change = row['trade_size'] - prev_size
                out.append(max(0, change))
            prev_size = row['trade_size']
        return pd.Series(out, index=group.index)
    df['overconfidence_score'] = df.groupby('trader_id').apply(lambda g: calc_overconfidence(g)).reset_index(level=0, drop=True)

    # recency bias: weight recent PnL heavily (exponential decay)
    def calc_recency(group, alpha=0.5):
        score = 0
        vals = []
        for pnl in group['pnl']:
            score = alpha * pnl + (1 - alpha) * score
            vals.append(score)
        return pd.Series(vals, index=group.index)
    df['recency_bias'] = df.groupby('trader_id').apply(lambda g: calc_recency(g)).reset_index(level=0, drop=True)

    # anchoring: deviation from trader's median entry price
    if 'entry_price' in df.columns:
        df['anchor_deviation'] = df.groupby('trader_id')['entry_price'].transform(lambda x: x - x.median())
    else:
        df['anchor_deviation'] = 0

    # impulse trading score: high trades per unit time after loss
    df['impulse_trading'] = df['impulsivity_index'] * (df['pnl'] < 0).astype(int)

    # ---- end bias metrics ----

    # behavioural drift: standardize drift score within each trader, scale to [~50]
    df['behavioural_drift_score'] = df.groupby('trader_id')['behavioural_drift_score'].transform(
        lambda x: (x - x.mean()) / (x.std() + 1e-6) * 10 + 50
    )

    # rolling drift score: short rolling mean to detect recent deviations
    df = df.sort_values(['trader_id', 'trade_number'])
    df['rolling_drift_score'] = df.groupby('trader_id')['behavioural_drift_score'].transform(
        lambda x: x.rolling(window=5, min_periods=1).mean()
    )

    # risk entropy: compute rolling entropy of discrete risk_level_score
    def rolling_entropy(series, window=5):
        out = []
        for i in range(len(series)):
            window_vals = series[max(0, i - window + 1): i + 1]
            probs = window_vals.value_counts(normalize=True)
            ent = -sum(p * np.log2(p) for p in probs if p > 0)
            out.append(ent)
        return pd.Series(out, index=series.index)

    import numpy as np
    df['risk_entropy'] = df.groupby('trader_id')['risk_level_score'].transform(
        lambda x: rolling_entropy(x, window=5)
    )

    # volatility sensitivity: keep existing volatility_reactivity_score as the sensitivity
    df['volatility_sensitivity'] = df['volatility_reactivity_score']

    # ---- behavioural state detection ----
    # simple thresholds on rolling drift score
    def state_from_score(score):
        if score >= 60:
            return 'Stable'
        elif score >= 40:
            return 'Escalation'
        elif score >= 20:
            return 'Bias Dominance'
        else:
            return 'Breakdown'
    df['behavioural_state'] = df['rolling_drift_score'].apply(state_from_score)
    # can track transitions by comparing consecutive states per trader
    df['state_transition'] = df.groupby('trader_id')['behavioural_state'].apply(lambda s: s.shift(1) + '->' + s)

    return df


if __name__ == "__main__":
    df = pd.read_csv("simulated_trades.csv")
    df = add_engineered_features(df)
    df.to_csv("engineered_trades.csv", index=False)
