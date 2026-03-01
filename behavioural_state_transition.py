"""
Behavioral State Transition Detection

Tracks 4 key behavioral phases and detects transitions:
1. Stable - Normal decision making, controlled risk
2. Escalation - Increased risk-taking, early drift signs
3. Bias Dominance - Psychological biases dominating decisions
4. Breakdown - Loss of control, reckless behavior
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from enum import Enum


class BehavioralState(Enum):
    """Behavioral state classification."""
    STABLE = "Stable"
    ESCALATION = "Escalation"
    BIAS_DOMINANCE = "Bias Dominance"
    BREAKDOWN = "Breakdown"


class StateTransitionDetector:
    """
    Detects behavioral state transitions based on bias metrics and decision patterns.
    """
    
    def __init__(self, window: int = 5):
        """
        Initialize state detector.
        
        Args:
            window: Rolling window for state calculation
        """
        self.window = window
    
    def _classify_state(self, 
                       rolling_drift_score: float,
                       overall_bias_score: float,
                       loss_aversion: float,
                       impulse_trading: float,
                       loss_streak: int,
                       leverage_escalation: float) -> BehavioralState:
        """
        Classify behavioral state based on multiple metrics.
        
        State Decision Logic:
        - Stable: drift<30, overall_bias<40, controlled loss streaks
        - Escalation: drift 30-50, increasing bias scores, emerging escalation
        - Bias Dominance: drift 50-70, multiple high biases, clear patterns
        - Breakdown: drift>70, very high bias, extreme metrics
        
        Args:
            rolling_drift_score: 0-100 drift metric
            overall_bias_score: 0-100 composite bias score
            loss_aversion: 0-100 loss aversion measure
            impulse_trading: 0-100 impulse trading tendency
            loss_streak: Consecutive loss count
            leverage_escalation: Rate of leverage increase
        
        Returns:
            BehavioralState enum value
        """
        
        # Breakdown: clear signs of loss of control
        if (rolling_drift_score > 70 or 
            overall_bias_score > 80 or 
            (impulse_trading > 75 and loss_streak > 3) or
            leverage_escalation > 1.5):
            return BehavioralState.BREAKDOWN
        
        # Bias Dominance: multiple high biases dominating behavior
        if (rolling_drift_score > 50 or
            overall_bias_score > 65 or
            (loss_aversion > 60 and impulse_trading > 60) or
            (leverage_escalation > 0.8 and loss_streak >= 2)):
            return BehavioralState.BIAS_DOMINANCE
        
        # Escalation: early signs of drift
        if (rolling_drift_score > 30 or
            overall_bias_score > 45 or
            leverage_escalation > 0.3 or
            loss_streak >= 2):
            return BehavioralState.ESCALATION
        
        # Stable: controlled behavior
        return BehavioralState.STABLE
    
    def detect_states(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add behavioral state classification to each trade.
        
        Args:
            df: DataFrame with required columns:
                - trader_id, trade_number, rolling_drift_score (or behavioral_drift_score)
                - overall_bias_score, loss_aversion, impulse_trading_score
                - loss_streak, leverage_escalation_rate
        
        Returns:
            DataFrame with added 'behavioral_state' column
        """
        df = df.copy()
        
        # Ensure required columns exist
        required_cols = ['trader_id', 'trade_number', 'loss_streak', 'leverage_escalation_rate']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")
        
        # Use rolling_drift_score if available, else behavioral_drift_score
        drift_col = 'rolling_drift_score' if 'rolling_drift_score' in df.columns else 'behavioural_drift_score'
        
        # Default values for bias columns if not present
        if 'overall_bias_score' not in df.columns:
            df['overall_bias_score'] = 50
        if 'loss_aversion' not in df.columns:
            df['loss_aversion'] = 30
        if 'impulse_trading_score' not in df.columns:
            df['impulse_trading_score'] = 30
        
        # Calculate states
        states = []
        for _, row in df.iterrows():
            state = self._classify_state(
                rolling_drift_score=row.get(drift_col, 50),
                overall_bias_score=row.get('overall_bias_score', 50),
                loss_aversion=row.get('loss_aversion', 30),
                impulse_trading=row.get('impulse_trading_score', 30),
                loss_streak=int(row.get('loss_streak', 0)),
                leverage_escalation=row.get('leverage_escalation_rate', 0)
            )
            states.append(state.value)
        
        df['behavioral_state'] = states
        return df
    
    def detect_transitions(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect state transitions (from state X to state Y).
        
        Args:
            df: DataFrame with 'behavioral_state' column
        
        Returns:
            DataFrame with added 'state_transition' and 'transition_type' columns
        """
        df = df.copy()
        
        if 'behavioral_state' not in df.columns:
            df = self.detect_states(df)
        
        # Sort by trader and trade number
        df = df.sort_values(['trader_id', 'trade_number']).reset_index(drop=True)
        
        transitions = []
        transition_types = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number')
            states = trader_df['behavioral_state'].values
            
            for i in range(len(states)):
                if i == 0:
                    transitions.append(f"START->{states[0]}")
                    transition_types.append("START")
                else:
                    prev_state = states[i-1]
                    curr_state = states[i]
                    transitions.append(f"{prev_state}->{curr_state}")
                    
                    # Classify transition type
                    state_order = {'Stable': 0, 'Escalation': 1, 'Bias Dominance': 2, 'Breakdown': 3}
                    if prev_state == curr_state:
                        transition_types.append("NO_CHANGE")
                    elif state_order.get(prev_state, 0) < state_order.get(curr_state, 0):
                        transition_types.append("DETERIORATION")
                    else:
                        transition_types.append("RECOVERY")
        
        df['state_transition'] = transitions
        df['transition_type'] = transition_types
        
        return df
    
    def get_state_transition_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get summary of all state transitions across traders.
        
        Returns:
            DataFrame with columns: trader_id, from_state, to_state, count, avg_duration_trades
        """
        if 'state_transition' not in df.columns:
            df = self.detect_transitions(df)
        
        transitions = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number')
            
            # Group consecutive same states to get duration
            for _, group_df in trader_df.groupby((trader_df['behavioral_state'] != trader_df['behavioral_state'].shift()).cumsum()):
                state = group_df['behavioral_state'].iloc[0]
                duration = len(group_df)
                
                # Get previous state
                idx = group_df.index[0]
                prev_idx = idx - 1
                if prev_idx >= df.index.min():
                    prev_state_row = df.loc[prev_idx]
                    if prev_state_row['trader_id'] == trader_id:
                        prev_state = prev_state_row['behavioral_state']
                    else:
                        prev_state = None
                else:
                    prev_state = None
                
                if prev_state is not None:
                    transitions.append({
                        'trader_id': trader_id,
                        'from_state': prev_state,
                        'to_state': state,
                        'duration_trades': duration,
                        'occurrence': 1
                    })
        
        transition_df = pd.DataFrame(transitions)
        if not transition_df.empty:
            summary = transition_df.groupby(['from_state', 'to_state']).agg({
                'duration_trades': 'mean',
                'occurrence': 'count'
            }).reset_index()
            summary.columns = ['from_state', 'to_state', 'avg_duration_trades', 'times_occurred']
            return summary
        else:
            return pd.DataFrame()
    
    def identify_critical_transitions(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Identify critical deteriorating transitions (toward worse states).
        
        Returns:
            DataFrame with trader_id, transition, trade_number, severity
        """
        if 'transition_type' not in df.columns:
            df = self.detect_transitions(df)
        
        critical = []
        
        for _, row in df[df['transition_type'] == 'DETERIORATION'].iterrows():
            severity = self._assess_severity(row)
            critical.append({
                'trader_id': row['trader_id'],
                'trade_number': row['trade_number'],
                'transition': row['state_transition'],
                'severity': severity,
                'drift_score': row.get('rolling_drift_score', row.get('behavioural_drift_score', np.nan))
            })
        
        return pd.DataFrame(critical).sort_values('severity', ascending=False)
    
    def _assess_severity(self, row) -> float:
        """Assess severity of a transition based on bias metrics."""
        bias_score = row.get('overall_bias_score', 50) / 100
        drift_score = row.get('rolling_drift_score', row.get('behavioural_drift_score', 50)) / 100
        
        # Combine factors (0-1)
        severity = (bias_score * 0.6 + drift_score * 0.4)
        return severity


def add_state_transitions(df: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    Convenience function to add state and transition detection to DataFrame.
    
    Args:
        df: Input trade data
        window: Rolling window size
    
    Returns: DataFrame with behavioral_state and state_transition columns
    """
    detector = StateTransitionDetector(window=window)
    df = detector.detect_states(df)
    df = detector.detect_transitions(df)
    return df


if __name__ == "__main__":
    # Example usage
    df = pd.read_csv("engineered_trades.csv")
    df = add_state_transitions(df)
    
    print("Behavioral State Distribution:")
    print(df['behavioral_state'].value_counts())
    
    print("\nSample State Transitions:")
    print(df[['trader_id', 'trade_number', 'behavioral_state', 'state_transition']].head(20))
    
    print("\nState Transition Summary:")
    detector = StateTransitionDetector()
    summary = detector.get_state_transition_summary(df)
    print(summary)
    
    print("\nCritical Deteriorating Transitions:")
    critical = detector.identify_critical_transitions(df)
    print(critical.head(10))
