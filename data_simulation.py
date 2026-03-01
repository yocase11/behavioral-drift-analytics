"""Synthetic dataset generation for trader behaviour simulation."""

import numpy as np
import pandas as pd


def simulate_trades(n_traders=1000, min_trades=50, max_trades=100, seed: int | None = 42):
    """Simulate trading behaviour for a set of traders.

    Each trader follows three behavioral phases: stable -> mild drift -> severe drift.
    Trade counts per trader are sampled uniformly between `min_trades` and `max_trades`.

    Returns a pandas DataFrame with engineered base columns for downstream processing.
    """
    if seed is not None:
        np.random.seed(seed)

    records = []

    # Phase probabilities
    phase_probs = {'stable': 0.6, 'mild': 0.3, 'severe': 0.1}
    phases = list(phase_probs.keys())
    probs = list(phase_probs.values())

    for trader in range(1, n_traders + 1):
        trades_per_trader = np.random.randint(min_trades, max_trades + 1)
        cumulative_loss = 0.0
        prev_pnl = 0.0
        prev_leverage = 1.0
        loss_streak = 0

        # Determine when drift starts for this trader
        drift_onset = np.random.randint(int(trades_per_trader * 0.3), int(trades_per_trader * 0.8))
        # Assign overall severity for the trader
        severity = np.random.choice(phases, p=probs)

        for trade in range(1, trades_per_trader + 1):
            # Baseline values
            position_size = np.random.uniform(1000, 10000)
            base_leverage = np.random.uniform(1, 3)
            base_volatility = np.random.uniform(0.1, 0.4)

            # Phase modifiers
            if trade < drift_onset:
                phase = 'stable'
            else:
                # after onset, behaviour depends on assigned severity
                if severity == 'stable':
                    phase = 'stable'
                elif severity == 'mild':
                    phase = 'mild'
                else:
                    # severe traders escalate faster after onset
                    phase = 'severe'

            # Modify leverage escalation and loss probability by phase
            if phase == 'stable':
                leverage_ratio = base_leverage + np.random.uniform(0, 0.5)
                loss_prob = 0.25
                impulsivity_scale = 1.0
                vol_multiplier = 1.0
            elif phase == 'mild':
                leverage_ratio = base_leverage + np.random.uniform(0.3, 1.5)
                loss_prob = 0.35
                impulsivity_scale = 0.8
                vol_multiplier = 1.5
            else:  # severe
                leverage_ratio = base_leverage + np.random.uniform(1.0, 3.0)
                loss_prob = 0.6
                impulsivity_scale = 0.5
                vol_multiplier = 2.0

            # simulate PnL with loss probability influenced by phase
            is_loss = np.random.rand() < loss_prob
            pnl_scale = position_size * 0.04 * leverage_ratio
            pnl = -abs(np.random.normal(loc= -pnl_scale * 0.5 if is_loss else pnl_scale * 0.5, scale=pnl_scale))
            if not is_loss:
                pnl = abs(np.random.normal(loc=pnl_scale * 0.5, scale=pnl_scale))

            cumulative_loss += -min(pnl, 0)

            # impulsivity: shorter between-trade times in drift phases
            time_between_trades = np.random.exponential(scale=60 * impulsivity_scale)

            market_volatility = base_volatility * (1 + np.random.rand() * vol_multiplier)
            risk_level_score = np.random.randint(1, 6)
            confidence_score = np.random.uniform(0, 1)

            reversal_flag = 1 if np.sign(pnl) != np.sign(prev_pnl) and trade > 1 else 0
            if pnl < 0:
                loss_streak += 1
            else:
                loss_streak = 0

            trade_frequency_index = max(0, 1 - time_between_trades / 300)
            leverage_escalation_rate = (leverage_ratio - prev_leverage) / (abs(prev_leverage) + 1e-6)
            volatility_sensitivity = market_volatility * risk_level_score

            # risk entropy: small random component; will be refined in feature engineering
            risk_entropy = np.random.uniform(0, 1)

            # behavioural drift score: lower during drift/severe phases
            base_drift = np.random.normal(loc=50, scale=8)
            if phase == 'stable':
                behavioural_drift_score = base_drift + np.random.normal(0, 2)
            elif phase == 'mild':
                behavioural_drift_score = base_drift - np.random.uniform(5, 12)
            else:
                behavioural_drift_score = base_drift - np.random.uniform(12, 25)

            irrational_flag = 1 if behavioural_drift_score < 40 or loss_streak >= 3 else 0

            records.append({
                'trader_id': trader,
                'trade_number': trade,
                'position_size': position_size,
                'leverage_ratio': leverage_ratio,
                'pnl': pnl,
                'cumulative_loss': cumulative_loss,
                'time_between_trades': time_between_trades,
                'market_volatility': market_volatility,
                'risk_level_score': risk_level_score,
                'confidence_score': confidence_score,
                'reversal_flag': reversal_flag,
                'loss_streak': loss_streak,
                'trade_frequency_index': trade_frequency_index,
                'leverage_escalation_rate': leverage_escalation_rate,
                'volatility_sensitivity': volatility_sensitivity,
                'risk_entropy': risk_entropy,
                'behavioural_drift_score': behavioural_drift_score,
                'irrational_trade_flag': irrational_flag,
                'phase': phase
            })
            prev_pnl = pnl
            prev_leverage = leverage_ratio
    return pd.DataFrame.from_records(records)


def main():
    df = simulate_trades()
    df.to_csv("simulated_trades.csv", index=False)
    print(f"Generated {len(df)} simulated trades")


if __name__ == "__main__":
    main()
