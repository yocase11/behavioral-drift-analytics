"""
Intervention Impact Measurement Engine

Tracks behavioral correction effectiveness by measuring:
1. Pre/Post Drift Reduction
2. Recovery Speed
3. Stability Improvement
4. Bias Score Changes
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Tuple
import warnings

warnings.filterwarnings('ignore')


class InterventionImpactAnalyzer:
    """
    Comprehensive intervention effectiveness analysis.
    """
    
    def __init__(self):
        pass
    
    # ========================= DRIFT REDUCTION ANALYSIS =========================
    
    def intervention_effectiveness(self, 
                                   engineered_df: pd.DataFrame,
                                   interventions_df: pd.DataFrame,
                                   window: int = 10) -> pd.DataFrame:
        """
        Compute pre/post mean rolling_drift_score around each intervention.
        
        Drift reduction = (post_mean - pre_mean) × -1
        Positive values = successful drift reduction
        
        Args:
            engineered_df: Trade data with rolling_drift_score
            interventions_df: Intervention events with trader_id and timestamp
            window: Trades to analyze before/after intervention
        
        Returns:
            DataFrame with pre_mean, post_mean, delta, drift_reduction_pct
        """
        results = []
        
        # Ensure timestamp columns are datetimes if present
        if 'timestamp' in engineered_df.columns:
            engineered_df = engineered_df.copy()
            engineered_df['timestamp'] = pd.to_datetime(engineered_df['timestamp'], errors='coerce')
        
        interventions_df = interventions_df.copy()
        if 'timestamp' in interventions_df.columns:
            interventions_df['timestamp'] = pd.to_datetime(interventions_df['timestamp'], errors='coerce')
        
        for _, row in interventions_df.iterrows():
            trader = row.get('trader_id')
            tstamp = row.get('timestamp')
            trader_df = engineered_df[engineered_df['trader_id'] == trader].sort_values('trade_number')
            
            if trader_df.empty:
                continue
            
            # Determine anchor trade index
            if 'timestamp' in trader_df.columns and pd.notna(tstamp):
                # Find last trade at or before intervention timestamp
                before = trader_df[trader_df['timestamp'] <= tstamp]
                if not before.empty:
                    anchor_idx = before['trade_number'].iloc[-1]
                else:
                    anchor_idx = trader_df['trade_number'].iloc[0]
            else:
                # Fallback: assume intervention applies to latest available trade
                anchor_idx = trader_df['trade_number'].iloc[-1]
            
            # Pre-window: trades before intervention
            pre_window = trader_df[(trader_df['trade_number'] >= (anchor_idx - window)) & 
                                  (trader_df['trade_number'] < anchor_idx)]
            
            # Post-window: trades after intervention
            post_window = trader_df[(trader_df['trade_number'] > anchor_idx) & 
                                   (trader_df['trade_number'] <= anchor_idx + window)]
            
            drift_col = 'rolling_drift_score' if 'rolling_drift_score' in trader_df.columns else 'behavioural_drift_score'
            
            pre_mean = float(pre_window[drift_col].mean()) if not pre_window.empty else np.nan
            post_mean = float(post_window[drift_col].mean()) if not post_window.empty else np.nan
            
            if np.isnan(pre_mean) or np.isnan(post_mean):
                delta = np.nan
                reduction_pct = np.nan
            else:
                delta = post_mean - pre_mean
                # Negative delta = improvement (drift reduced)
                reduction_pct = (pre_mean - post_mean) / (pre_mean + 1e-6) * 100
            
            results.append({
                'trader_id': trader,
                'intervention_time': tstamp,
                'anchor_trade': anchor_idx,
                'pre_mean_drift': pre_mean,
                'post_mean_drift': post_mean,
                'drift_delta': delta,
                'drift_reduction_pct': reduction_pct,
                'pre_trades_count': len(pre_window),
                'post_trades_count': len(post_window),
                'effectiveness': 'SUCCESS' if (not np.isnan(reduction_pct) and reduction_pct > 10) else (
                    'PARTIAL' if (not np.isnan(reduction_pct) and reduction_pct > 0) else 'NO_IMPROVEMENT'
                )
            })
        
        return pd.DataFrame(results)
    
    # ========================= RECOVERY SPEED ANALYSIS =========================
    
    def analyze_recovery_speed(self,
                               engineered_df: pd.DataFrame,
                               interventions_df: pd.DataFrame,
                               reference_metric: str = 'rolling_drift_score') -> pd.DataFrame:
        """
        Measure how quickly the target metric (drift/bias) recovers toward normal after intervention.
        
        Recovery Speed Score (0-100):
        - 100 = Instant recovery (metric normal within 1-2 trades)
        - 70-90 = Fast recovery (3-5 trades)
        - 40-70 = Moderate recovery (6-10 trades)
        - 0-40 = Slow/No recovery (>10 trades or worsening)
        
        Args:
            engineered_df: Trade data
            interventions_df: Intervention events
            reference_metric: Metric to track recovery ('rolling_drift_score', 'overall_bias_score', etc.)
        
        Returns:
            DataFrame with recovery metrics
        """
        results = []
        
        for _, int_row in interventions_df.iterrows():
            trader = int_row.get('trader_id')
            trader_df = engineered_df[engineered_df['trader_id'] == trader].sort_values('trade_number')
            
            if trader_df.empty or reference_metric not in trader_df.columns:
                continue
            
            # Use last trade as anchor if timestamp not available
            anchor_idx = trader_df['trade_number'].iloc[-1]
            
            # Get post-intervention behavior (20 trades)
            post_df = trader_df[trader_df['trade_number'] > anchor_idx].head(20)
            
            if post_df.empty:
                continue
            
            # Calculate baseline (pre-intervention mean)
            pre_df = trader_df[trader_df['trade_number'] <= anchor_idx].tail(10)
            baseline = pre_df[reference_metric].mean()
            threshold = baseline * 0.9  # Recovery = within 10% of baseline
            
            # Find trades to recovery
            metric_vals = post_df[reference_metric].values
            recovered_at = None
            
            for i, val in enumerate(metric_vals):
                if abs(val - baseline) / (abs(baseline) + 1e-6) < 0.1:
                    recovered_at = i + 1
                    break
            
            # Calculate recovery speed score
            if recovered_at is None:
                # No recovery in observation window
                recovery_speed = 10  # 0-40 range
                days_to_recovery = np.nan
            elif recovered_at <= 2:
                recovery_speed = 95  # 90-100
                days_to_recovery = recovered_at
            elif recovered_at <= 5:
                recovery_speed = 75  # 70-80
                days_to_recovery = recovered_at
            elif recovered_at <= 10:
                recovery_speed = 55  # 40-70
                days_to_recovery = recovered_at
            else:
                recovery_speed = 25  # 0-40
                days_to_recovery = recovered_at
            
            results.append({
                'trader_id': trader,
                'intervention_date': int_row.get('timestamp'),
                'baseline_metric_value': baseline,
                'recovered_at_trade': recovered_at,
                'recovery_speed_score': recovery_speed,
                'post_intervention_stability': np.std(metric_vals) if len(metric_vals) > 1 else np.nan
            })
        
        return pd.DataFrame(results)
    
    # ========================= STABILITY IMPROVEMENT ANALYSIS =========================
    
    def analyze_stability_improvement(self,
                                      engineered_df: pd.DataFrame,
                                      interventions_df: pd.DataFrame,
                                      window: int = 10) -> pd.DataFrame:
        """
        Measure behavioral stability improvement (reduced volatility/variance).
        
        Compares drift metric volatility before/after intervention.
        
        Stability Score (0-100):
        - Low volatility decrease = poor intervention
        - High volatility decrease = effective intervention
        
        Args:
            engineered_df: Trade data
            interventions_df: Intervention events
            window: Window to calculate volatility
        
        Returns:
            DataFrame with stability metrics
        """
        results = []
        
        drift_col = 'rolling_drift_score' if 'rolling_drift_score' in engineered_df.columns else 'behavioural_drift_score'
        
        for _, int_row in interventions_df.iterrows():
            trader = int_row.get('trader_id')
            trader_df = engineered_df[engineered_df['trader_id'] == trader].sort_values('trade_number')
            
            if trader_df.empty:
                continue
            
            anchor_idx = trader_df['trade_number'].iloc[-1]
            
            # Pre-intervention stability
            pre_df = trader_df[(trader_df['trade_number'] >= (anchor_idx - window)) & 
                              (trader_df['trade_number'] < anchor_idx)]
            pre_volatility = pre_df[drift_col].std() if not pre_df.empty else np.nan
            
            # Post-intervention stability
            post_df = trader_df[(trader_df['trade_number'] > anchor_idx) & 
                               (trader_df['trade_number'] <= anchor_idx + window)]
            post_volatility = post_df[drift_col].std() if not post_df.empty else np.nan
            
            # Calculate stability improvement
            if np.isnan(pre_volatility) or np.isnan(post_volatility):
                stability_improvement_pct = np.nan
                stability_score = np.nan
            else:
                stability_improvement_pct = (pre_volatility - post_volatility) / (pre_volatility + 1e-6) * 100
                # Score: 50 = no change, 100 = perfect stabilization
                stability_score = 50 + (stability_improvement_pct / 2)
                stability_score = max(0, min(100, stability_score))
            
            results.append({
                'trader_id': trader,
                'intervention_date': int_row.get('timestamp'),
                'pre_drift_volatility': pre_volatility,
                'post_drift_volatility': post_volatility,
                'volatility_reduction_pct': stability_improvement_pct,
                'stability_score': stability_score
            })
        
        return pd.DataFrame(results)
    
    # ========================= BIAS SCORE CHANGES =========================
    
    def analyze_bias_changes(self,
                            engineered_df: pd.DataFrame,
                            interventions_df: pd.DataFrame,
                            bias_cols: list = None,
                            window: int = 5) -> pd.DataFrame:
        """
        Measure changes in cognitive bias scores post-intervention.
        
        Positive change = reduction in bias (improvement).
        
        Args:
            engineered_df: Trade data with bias columns
            interventions_df: Intervention events
            bias_cols: Bias columns to analyze
            window: Trades before/after to compare
        
        Returns:
            DataFrame with bias change metrics
        """
        if bias_cols is None:
            bias_cols = ['loss_aversion', 'overconfidence_score', 'recency_bias',
                        'anchoring_bias', 'impulse_trading_score', 'overall_bias_score']
        
        results = []
        
        for _, int_row in interventions_df.iterrows():
            trader = int_row.get('trader_id')
            trader_df = engineered_df[engineered_df['trader_id'] == trader].sort_values('trade_number')
            
            if trader_df.empty:
                continue
            
            anchor_idx = trader_df['trade_number'].iloc[-1]
            
            # Pre and post windows
            pre_df = trader_df[(trader_df['trade_number'] >= (anchor_idx - window)) & 
                              (trader_df['trade_number'] < anchor_idx)]
            post_df = trader_df[(trader_df['trade_number'] > anchor_idx) & 
                               (trader_df['trade_number'] <= anchor_idx + window)]
            
            bias_changes = {
                'trader_id': trader,
                'intervention_date': int_row.get('timestamp')
            }
            
            for bias_col in bias_cols:
                if bias_col not in engineered_df.columns:
                    continue
                
                pre_mean = pre_df[bias_col].mean() if not pre_df.empty else np.nan
                post_mean = post_df[bias_col].mean() if not post_df.empty else np.nan
                
                if np.isnan(pre_mean) or np.isnan(post_mean):
                    change = np.nan
                else:
                    # Negative = improvement (bias reduced)
                    change = post_mean - pre_mean
                
                bias_changes[f'{bias_col}_pre'] = pre_mean
                bias_changes[f'{bias_col}_post'] = post_mean
                bias_changes[f'{bias_col}_change'] = change
            
            results.append(bias_changes)
        
        return pd.DataFrame(results)
    
    # ========================= COMPREHENSIVE IMPACT SUMMARY =========================
    
    def comprehensive_intervention_impact(self,
                                          engineered_df: pd.DataFrame,
                                          interventions_df: pd.DataFrame,
                                          window: int = 10) -> Dict:
        """
        Generate comprehensive intervention impact report.
        
        Returns:
            Dictionary with multiple analysis DataFrames
        """
        return {
            'drift_reduction': self.intervention_effectiveness(engineered_df, interventions_df, window),
            'recovery_speed': self.analyze_recovery_speed(engineered_df, interventions_df),
            'stability': self.analyze_stability_improvement(engineered_df, interventions_df, window),
            'bias_changes': self.analyze_bias_changes(engineered_df, interventions_df, window=window)
        }
    
    def generate_impact_summary(self, 
                               engineered_df: pd.DataFrame,
                               interventions_df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate single summary row per intervention with key metrics.
        
        Returns:
            DataFrame with trader_id, date, drift_reduction, recovery_speed, stability_score
        """
        impact = self.comprehensive_intervention_impact(engineered_df, interventions_df)
        
        # Merge all analyses
        summary = impact['drift_reduction'][['trader_id', 'intervention_time', 'drift_reduction_pct', 'effectiveness']].copy()
        
        # Add recovery speed
        if not impact['recovery_speed'].empty:
            recovery = impact['recovery_speed'][['trader_id', 'recovery_speed_score']].drop_duplicates(subset=['trader_id'], keep='first')
            summary = summary.merge(recovery, on='trader_id', how='left')
        
        # Add stability
        if not impact['stability'].empty:
            stability = impact['stability'][['trader_id', 'stability_score']].drop_duplicates(subset=['trader_id'], keep='first')
            summary = summary.merge(stability, on='trader_id', how='left')
        
        # Calculate overall intervention success score
        drift_pct = summary.get('drift_reduction_pct', pd.Series(dtype=float))
        if isinstance(drift_pct, pd.Series):
            drift_component = drift_pct.fillna(0) / 100 * 0.4
        else:
            drift_component = (drift_pct or 0) / 100 * 0.4
            
        recovery_score = summary.get('recovery_speed_score', pd.Series(dtype=float))
        if isinstance(recovery_score, pd.Series):
            recovery_component = recovery_score.fillna(50) / 100 * 0.3
        else:
            recovery_component = (recovery_score or 50) / 100 * 0.3
            
        stability_score = summary.get('stability_score', pd.Series(dtype=float))
        if isinstance(stability_score, pd.Series):
            stability_component = stability_score.fillna(50) / 100 * 0.3
        else:
            stability_component = (stability_score or 50) / 100 * 0.3
        
        summary['intervention_success_score'] = (drift_component + recovery_component + stability_component) * 100
        
        return summary.sort_values('intervention_success_score', ascending=False)


# Convenience functions
def intervention_effectiveness(engineered_df: pd.DataFrame, 
                              interventions_df: pd.DataFrame, 
                              window: int = 10) -> pd.DataFrame:
    """Legacy function - Compute intervention effectiveness."""
    analyzer = InterventionImpactAnalyzer()
    return analyzer.intervention_effectiveness(engineered_df, interventions_df, window)


def analyze_all_interventions(engineered_df: pd.DataFrame,
                             interventions_df: pd.DataFrame) -> Dict:
    """
    Comprehensive analysis of all interventions.
    """
    analyzer = InterventionImpactAnalyzer()
    return analyzer.comprehensive_intervention_impact(engineered_df, interventions_df)


if __name__ == "__main__":
    # Example usage
    df = pd.read_csv("engineered_trades.csv")
    interventions = pd.read_csv("interventions.csv")
    
    analyzer = InterventionImpactAnalyzer()
    
    print("=" * 80)
    print("INTERVENTION IMPACT ANALYSIS")
    print("=" * 80)
    
    print("\n1. DRIFT REDUCTION:")
    drift = analyzer.intervention_effectiveness(df, interventions)
    print(drift)
    
    print("\n2. RECOVERY SPEED:")
    recovery = analyzer.analyze_recovery_speed(df, interventions)
    print(recovery)
    
    print("\n3. STABILITY IMPROVEMENT:")
    stability = analyzer.analyze_stability_improvement(df, interventions)
    print(stability)
    
    print("\n4. COMPREHENSIVE SUMMARY:")
    summary = analyzer.generate_impact_summary(df, interventions)
    print(summary)
