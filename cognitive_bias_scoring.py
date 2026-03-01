"""
Comprehensive Cognitive Bias Scoring Framework

Quantifies 5 key psychological decision patterns:
1. Loss Aversion - Fear of losses relative to gains
2. Overconfidence - Excessive self-assurance in abilities
3. Recency Bias - Overweighting recent outcomes
4. Anchoring Bias - Reliance on initial information
5. Impulse Trading Score - Impulsive trading after losses
"""

import pandas as pd
import numpy as np
from typing import Tuple, Dict


class CognitiveBiasScorer:
    """
    Computes explicit cognitive bias metrics for trader behavior analysis.
    
    Each bias is scaled 0-100 where higher = stronger bias manifestation.
    """
    
    def __init__(self, lookback_window: int = 10):
        """
        Initialize bias scorer.
        
        Args:
            lookback_window: Number of recent trades to analyze for bias patterns
        """
        self.window = lookback_window
    
    # ========================= BIAS METRIC 1: LOSS AVERSION =========================
    
    def calculate_loss_aversion(self, df: pd.DataFrame) -> pd.Series:
        """
        Loss Aversion: Tendency to weight losses more heavily than equivalent gains.
        
        Formula: (Recent Losses) / (Recent Gains + epsilon)
        Scaled to 0-100 range.
        
        High Loss Aversion (>60):
        - Traders avoid taking risks despite positive expected value
        - Pattern: Reluctance to add to winning positions
        - Expected PnL Impact: -8 to -15%
        
        Returns: Series indexed by df.index with loss aversion scores [0-100]
        """
        loss_aversion_scores = []
        
        # Group by trader and calculate for each trade
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number').reset_index(drop=True)
            scores = []
            
            for i in range(len(trader_df)):
                # Get recent trades (lookback window)
                start_idx = max(0, i - self.window + 1)
                recent = trader_df.iloc[start_idx:i+1]
                
                # Calculate losses and gains
                losses = recent[recent['pnl'] < 0]['pnl'].abs().sum()
                gains = recent[recent['pnl'] > 0]['pnl'].sum()
                
                # Ratio: higher ratio = higher loss aversion
                ratio = losses / (gains + 1e-6)
                # Scale to [0, 100]: use sigmoid-like scaling
                score = 100 * (1 - np.exp(-ratio)) if ratio > 0 else 0
                scores.append(min(100, score))
            
            loss_aversion_scores.extend(scores)
        
        return pd.Series(loss_aversion_scores, index=df.index)
    
    # ========================= BIAS METRIC 2: OVERCONFIDENCE =========================
    
    def calculate_overconfidence(self, df: pd.DataFrame) -> pd.Series:
        """
        Overconfidence Bias: Excessive increase in position size after wins.
        
        Formula: Post-win increase in position size / baseline position size
        Scaled to 0-100.
        
        High Overconfidence (>65):
        - Traders increase size aggressively after wins
        - Pattern: "Hot hand" fallacy and illusion of control
        - Expected PnL Impact: -6 to -18%
        
        Returns: Series with overconfidence scores [0-100]
        """
        overconfidence_scores = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number').reset_index(drop=True)
            scores = []
            
            baseline_size = trader_df['position_size'].mean()
            consecutive_wins = 0
            
            for i in range(len(trader_df)):
                current_row = trader_df.iloc[i]
                
                if i == 0:
                    scores.append(0)
                    continue
                
                # Track consecutive wins
                if current_row['pnl'] > 0:
                    consecutive_wins += 1
                else:
                    consecutive_wins = 0
                
                # Size increase after win streak
                if consecutive_wins > 0:
                    recent = trader_df.iloc[max(0, i-self.window):i+1]
                    win_trades = recent[recent['pnl'] > 0]
                    
                    if len(win_trades) > 1:
                        avg_win_size = win_trades['position_size'].mean()
                        size_increase = (avg_win_size - baseline_size) / baseline_size
                        # Scale conviction: multiple wins → higher confidence
                        conviction_multiplier = min(consecutive_wins / 3.0, 1.5)
                        score = 100 * (size_increase * conviction_multiplier)
                        scores.append(max(0, min(100, score)))
                    else:
                        scores.append(0)
                else:
                    scores.append(0)
            
            overconfidence_scores.extend(scores)
        
        return pd.Series(overconfidence_scores, index=df.index)
    
    # ========================= BIAS METRIC 3: RECENCY BIAS =========================
    
    def calculate_recency_bias(self, df: pd.DataFrame, decay_factor: float = 0.6) -> pd.Series:
        """
        Recency Bias: Overweighting recent events in decision making.
        
        Formula: Exponential moving average of recent PnL with decay
        Returns 0-100 based on magnitude of recent deviation.
        
        High Recency Bias (>70):
        - Traders overreact to very recent trades
        - Pattern: Rapid strategy shifts after short-term results
        - Expected PnL Impact: -5 to -14%
        
        Args:
            decay_factor: Weighting of recent vs historical (0-1)
        
        Returns: Series with recency bias scores [0-100]
        """
        recency_scores = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number').reset_index(drop=True)
            scores = []
            
            ema = 0
            max_recent_pnl = trader_df['pnl'].abs().max() + 1e-6
            cumsum = 0
            
            for i, row in trader_df.iterrows():
                # Exponential moving average of normalized PnL
                current_pnl_norm = row['pnl'] / max_recent_pnl
                ema = decay_factor * current_pnl_norm + (1 - decay_factor) * ema
                
                # Efficient cumulative mean calculation
                cumsum += row['pnl']
                historical_mean = cumsum / (i + 1)
                deviation = abs(row['pnl'] - historical_mean) / max_recent_pnl
                
                score = 100 * (abs(ema) + deviation * 0.5)
                scores.append(min(100, score))
            
            recency_scores.extend(scores)
        
        return pd.Series(recency_scores, index=df.index)
    
    # ========================= BIAS METRIC 4: ANCHORING BIAS =========================
    
    def calculate_anchoring_bias(self, df: pd.DataFrame) -> pd.Series:
        """
        Anchoring Bias: Reliance on first/initial reference points.
        
        Formula: Deviation from trader's median entry price / current volatility
        Scaled to 0-100.
        
        High Anchoring (>55):
        - Traders hold losing positions too long (anchored to entry price)
        - Pattern: Inability to accept loss and move on
        - Expected PnL Impact: -4 to -12%
        
        Returns: Series with anchoring bias scores [0-100]
        """
        anchoring_scores = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number').reset_index(drop=True)
            scores = []
            
            # Calculate trader's median/anchored entry price
            anchor_price = trader_df['position_size'].median()
            trader_volatility = trader_df['market_volatility'].mean() + 1e-6
            
            for i, row in trader_df.iterrows():
                # Measure how much price has deviated from anchor
                # Proxy: cumulative_loss as indication of how far from anchor
                if row['cumulative_loss'] > 0:
                    deviation_magnitude = row['cumulative_loss'] / (anchor_price + 1e-6)
                    # Scale by whether trader is "holding losers"
                    holding_loser = 1 if row['pnl'] < 0 and row['loss_streak'] > 2 else 0.3
                    
                    score = 100 * deviation_magnitude * holding_loser
                    scores.append(min(100, score))
                else:
                    scores.append(0)
            
            anchoring_scores.extend(scores)
        
        return pd.Series(anchoring_scores, index=df.index)
    
    # ========================= BIAS METRIC 5: IMPULSE TRADING SCORE =========================
    
    def calculate_impulse_trading(self, df: pd.DataFrame) -> pd.Series:
        """
        Impulse Trading Score: Impulsive trading immediately after losses.
        
        Formula: Impulsivity Index × Consecutive Loss Indicator
        Scaled 0-100.
        
        High Impulse Trading (>60):
        - Traders execute trades quickly after losses
        - Pattern: Revenge trading, hot-hand reversal attempts
        - Expected PnL Impact: -7 to -20%
        
        Returns: Series with impulse trading scores [0-100]
        """
        impulse_scores = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number').reset_index(drop=True)
            scores = []
            
            for i, row in trader_df.iterrows():
                # Impulsivity: inverse of time between trades (quick = impulsive)
                time_factor = row.get('time_between_trades', 60)
                impulsivity = 1 / (1 + time_factor / 60)  # Normalized to [0,1]
                
                # Loss trigger
                loss_streak = row.get('loss_streak', 0)
                loss_magnitude = abs(row['pnl']) if row['pnl'] < 0 else 0
                
                # Combine: recent loss + short time interval = high impulse score
                recent_loss_signal = 1 if loss_streak >= 2 else 0.5 if loss_streak == 1 else 0
                
                # Scale based on loss magnitude
                max_loss = df['pnl'].abs().max() + 1e-6
                loss_weight = (loss_magnitude / max_loss) * 2
                
                score = 100 * impulsivity * (recent_loss_signal + loss_weight) / 2
                scores.append(min(100, score))
            
            impulse_scores.extend(scores)
        
        return pd.Series(impulse_scores, index=df.index)
    
    # ========================= COMPOSITE SCORE =========================
    
    def calculate_overall_bias_score(self, 
                                     loss_aversion: pd.Series,
                                     overconfidence: pd.Series,
                                     recency_bias: pd.Series,
                                     anchoring: pd.Series,
                                     impulse_trading: pd.Series,
                                     weights: Dict[str, float] = None) -> pd.Series:
        """
        Calculate weighted composite bias score.
        
        Default weights prioritize trader-impacting biases:
        - Loss Aversion: 25% (biggest PnL drag)
        - Impulse Trading: 25% (revenge trading losses)
        - Recency Bias: 20% (strategy whipsaw)
        - Overconfidence: 20% (position sizing risk)
        - Anchoring: 10% (holding losers)
        
        Args:
            weights: Optional custom weights dict
        
        Returns: Composite bias score [0-100]
        """
        if weights is None:
            weights = {
                'loss_aversion': 0.25,
                'impulse_trading': 0.25,
                'recency_bias': 0.20,
                'overconfidence': 0.20,
                'anchoring': 0.10
            }
        
        total_weight = sum(weights.values())
        
        composite = (
            loss_aversion * weights.get('loss_aversion', 0) +
            overconfidence * weights.get('overconfidence', 0) +
            recency_bias * weights.get('recency_bias', 0) +
            anchoring * weights.get('anchoring', 0) +
            impulse_trading * weights.get('impulse_trading', 0)
        ) / total_weight
        
        return composite.clip(0, 100)
    
    # ========================= MAIN SCORING METHOD =========================
    
    def score_trader_biases(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all bias metrics for input dataframe.
        
        Args:
            df: DataFrame with columns: trader_id, trade_number, pnl, position_size,
                                       loss_streak, cumulative_loss, time_between_trades,
                                       market_volatility
        
        Returns: DataFrame with added bias metric columns:
                 - loss_aversion, overconfidence_score, recency_bias,
                 - anchoring_bias, impulse_trading_score
                 - overall_bias_score
        """
        df = df.copy()
        
        # Calculate individual bias metrics
        df['loss_aversion'] = self.calculate_loss_aversion(df)
        df['overconfidence_score'] = self.calculate_overconfidence(df)
        df['recency_bias'] = self.calculate_recency_bias(df)
        df['anchoring_bias'] = self.calculate_anchoring_bias(df)
        df['impulse_trading_score'] = self.calculate_impulse_trading(df)
        
        # Calculate composite score
        df['overall_bias_score'] = self.calculate_overall_bias_score(
            df['loss_aversion'],
            df['overconfidence_score'],
            df['recency_bias'],
            df['anchoring_bias'],
            df['impulse_trading_score']
        )
        
        return df


# Convenience function
def add_cognitive_biases(df: pd.DataFrame, window: int = 10) -> pd.DataFrame:
    """
    Add cognitive bias scores to DataFrame.
    
    Args:
        df: Input trade data
        window: Lookback window for bias calculation
    
    Returns: DataFrame with bias metrics added
    """
    scorer = CognitiveBiasScorer(lookback_window=window)
    return scorer.score_trader_biases(df)


if __name__ == "__main__":
    # Example usage
    df = pd.read_csv("engineered_trades.csv")
    df_with_biases = add_cognitive_biases(df)
    print(df_with_biases[['trader_id', 'loss_aversion', 'overconfidence_score', 
                          'recency_bias', 'anchoring_bias', 'impulse_trading_score', 
                          'overall_bias_score']].head(20))
    print("\nBias statistics:")
    print(df_with_biases[['loss_aversion', 'overconfidence_score', 'recency_bias', 
                          'anchoring_bias', 'impulse_trading_score', 'overall_bias_score']].describe())
