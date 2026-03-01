"""
Comprehensive Bias-to-PnL Impact Analysis

Quantifies how each cognitive bias statistically and economically impacts trading performance.
Provides both correlation analysis and causal impact estimation.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from scipy import stats


class BiasPnLAnalyzer:
    """
    Analyzes impact of cognitive biases on PnL outcomes with statistical rigor.
    """
    
    def __init__(self):
        pass
    
    def calculate_bias_pnl_correlation(self, df: pd.DataFrame, biases: List[str] = None) -> pd.DataFrame:
        """
        Calculate correlation between each bias and PnL outcomes.
        
        Args:
            df: Trade data with bias and pnl columns
            biases: List of bias columns to analyze (auto-detect if None)
        
        Returns:
            DataFrame with bias name, correlation, p-value, and interpretation
        """
        if biases is None:
            biases = [c for c in df.columns if 'bias' in c or 'score' in c and 'loss_aversion' in c]
        
        results = []
        
        for col in biases:
            if col not in df.columns:
                continue
            
            # Remove NaN values for correlation
            mask = df[col].notna() & df['pnl'].notna()
            if mask.sum() < 10:
                continue
            
            bias_vals = df.loc[mask, col].values
            pnl_vals = df.loc[mask, 'pnl'].values
            
            # Pearson correlation with p-value
            corr, p_value = stats.pearsonr(bias_vals, pnl_vals)
            
            # Interpretation
            if abs(corr) < 0.1:
                strength = "Very Weak"
            elif abs(corr) < 0.3:
                strength = "Weak"
            elif abs(corr) < 0.5:
                strength = "Moderate"
            elif abs(corr) < 0.7:
                strength = "Strong"
            else:
                strength = "Very Strong"
            
            direction = "Negative (bias increases → lower PnL)" if corr < 0 else "Positive"
            
            results.append({
                'bias': col,
                'correlation': corr,
                'p_value': p_value,
                'significant': 'Yes' if p_value < 0.05 else 'No',
                'strength': strength,
                'direction': direction
            })
        
        return pd.DataFrame(results).sort_values('correlation')
    
    def calculate_expected_pnl_impact(self, df: pd.DataFrame, 
                                      biases: List[str] = None,
                                      quantiles: List[float] = None) -> pd.DataFrame:
        """
        Estimate expected PnL impact at different bias levels using quantile regression.
        
        Formula: Expected PnL loss = slope × bias_level
        
        Example: "High Loss Aversion (75th percentile) → -14% Expected PnL"
        
        Args:
            df: Trade data
            biases: Bias columns to analyze
            quantiles: Quantile levels [0.25, 0.50, 0.75] representing Low/Med/High
        
        Returns:
            DataFrame with bias, quantile level, expected PnL impact
        """
        if biases is None:
            biases = ['loss_aversion', 'overconfidence_score', 'recency_bias', 
                     'anchoring_bias', 'impulse_trading_score']
        
        if quantiles is None:
            quantiles = [0.25, 0.50, 0.75]
        
        results = []
        
        for col in biases:
            if col not in df.columns:
                continue
            
            mask = df[col].notna() & df['pnl'].notna()
            if mask.sum() < 10:
                continue
            
            bias_vals = df.loc[mask, col].values
            pnl_vals = df.loc[mask, 'pnl'].values
            
            # Linear regression slope (PnL change per unit bias increase)
            coeffs = np.polyfit(bias_vals, pnl_vals, 1)
            slope = coeffs[0]  # PnL change per bias point
            
            # Calculate baseline PnL
            baseline_pnl = pnl_vals.mean()
            
            # For each quantile level, estimate impact
            for q in quantiles:
                bias_level = np.quantile(bias_vals, q)
                expected_pnl = baseline_pnl + (slope * bias_level)
                
                # Calculate as percentage of baseline
                pnl_impact_pct = ((expected_pnl - baseline_pnl) / abs(baseline_pnl)) * 100 if baseline_pnl != 0 else 0
                
                # Categorize level
                if q <= 0.33:
                    level_desc = "Low"
                elif q <= 0.67:
                    level_desc = "Medium"
                else:
                    level_desc = "High"
                
                results.append({
                    'bias': col,
                    'level': level_desc,
                    'quantile': q,
                    'bias_value': bias_level,
                    'expected_pnl': expected_pnl,
                    'pnl_impact_pct': pnl_impact_pct,
                    'baseline_pnl': baseline_pnl
                })
        
        df_results = pd.DataFrame(results)
        # Add interpretation
        df_results['interpretation'] = df_results.apply(
            lambda r: f"{r['bias']} ({r['level']}: {r['bias_value']:.0f}) → {r['pnl_impact_pct']:.1f}% Expected PnL Impact",
            axis=1
        )
        return df_results
    
    def bias_segmentation_analysis(self, df: pd.DataFrame, bias_col: str = 'overall_bias_score') -> pd.DataFrame:
        """
        Segment traders by bias level and analyze PnL by segment.
        
        Creates segments: Low Bias (0-40), Medium (40-60), High (60-80), Extreme (80-100)
        
        Args:
            df: Trade data with overall_bias_score
        
        Returns:
            DataFrame with segment statistics
        """
        if bias_col not in df.columns:
            return pd.DataFrame()
        
        # Create bias segments
        bins = [0, 40, 60, 80, 100]
        labels = ['Low Bias', 'Medium Bias', 'High Bias', 'Extreme Bias']
        df['bias_segment'] = pd.cut(df[bias_col], bins=bins, labels=labels, include_lowest=True)
        
        results = []
        
        for segment in labels:
            segment_df = df[df['bias_segment'] == segment]
            
            if len(segment_df) == 0:
                continue
            
            avg_pnl = segment_df['pnl'].mean()
            std_pnl = segment_df['pnl'].std()
            median_pnl = segment_df['pnl'].median()
            win_rate = (segment_df['pnl'] > 0).sum() / len(segment_df)
            avg_draw_down = segment_df[segment_df['pnl'] < 0]['pnl'].mean()
            sharpe = avg_pnl / std_pnl if std_pnl > 0 else 0
            
            num_trades = len(segment_df)
            num_traders = segment_df['trader_id'].nunique()
            
            results.append({
                'segment': segment,
                'num_trades': num_trades,
                'num_traders': num_traders,
                'avg_pnl': avg_pnl,
                'median_pnl': median_pnl,
                'std_pnl': std_pnl,
                'win_rate': win_rate,
                'avg_drawdown': avg_draw_down,
                'sharpe_ratio': sharpe
            })
        
        return pd.DataFrame(results)
    
    def per_bias_pnl_impact(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detailed breakdown of each bias's PnL impact with quantification.
        
        Returns:
            Formatted summary table for presentation
        """
        bias_cols = ['loss_aversion', 'overconfidence_score', 'recency_bias', 
                     'anchoring_bias', 'impulse_trading_score']
        
        impact_data = self.calculate_expected_pnl_impact(df)
        
        # Create summary by bias
        summary = []
        for bias in bias_cols:
            bias_data = impact_data[impact_data['bias'] == bias]
            
            if bias_data.empty:
                continue
            
            # Get high vs low impact
            high_impact = bias_data[bias_data['level'] == 'High'].iloc[0] if (bias_data['level'] == 'High').any() else None
            low_impact = bias_data[bias_data['level'] == 'Low'].iloc[0] if (bias_data['level'] == 'Low').any() else None
            
            if high_impact is not None and low_impact is not None:
                impact_delta = high_impact['pnl_impact_pct'] - low_impact['pnl_impact_pct']
                
                summary.append({
                    'bias': bias.replace('_', ' ').title(),
                    'low_bias_pnl': low_impact['pnl_impact_pct'],
                    'high_bias_pnl': high_impact['pnl_impact_pct'],
                    'pnl_spread': impact_delta,
                    'implication': f"High {bias} traders underperform by ~{abs(impact_delta):.1f}%"
                })
        
        return pd.DataFrame(summary)
    
    def identify_bias_pnl_drivers(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Identify which biases have strongest impact on PnL volatility and losses.
        
        Ranks biases by:
        1. Correlation strength with negative PnL
        2. Frequency of occurrence with losses
        3. Average loss magnitude when bias is high
        
        Returns:
            DataFrame with bias impact ranking
        """
        bias_cols = ['loss_aversion', 'overconfidence_score', 'recency_bias',
                     'anchoring_bias', 'impulse_trading_score']
        
        rankings = []
        
        for col in bias_cols:
            if col not in df.columns:
                continue
            
            # Filter for high bias instances
            mask = (df[col] > df[col].quantile(0.75))
            high_bias_df = df[mask]
            
            if len(high_bias_df) == 0:
                continue
            
            # Metrics
            loss_frequency = (high_bias_df['pnl'] < 0).sum() / len(high_bias_df)
            avg_loss_when_high_bias = high_bias_df[high_bias_df['pnl'] < 0]['pnl'].mean()
            pnl_std_when_high = high_bias_df['pnl'].std()
            
            # Correlation with losses specifically
            loss_mask = df['pnl'] < 0
            if loss_mask.sum() > 0:
                loss_corr = df.loc[loss_mask, col].corr(df.loc[loss_mask, 'pnl'])
            else:
                loss_corr = 0
            
            # Impact score (weighted combination)
            impact_score = (loss_frequency * 0.4 + abs(loss_corr) * 0.6)
            
            rankings.append({
                'bias': col.replace('_', ' ').title(),
                'loss_frequency_at_high': loss_frequency,
                'avg_loss_magnitude': avg_loss_when_high_bias,
                'pnl_volatility_at_high': pnl_std_when_high,
                'loss_correlation': loss_corr,
                'impact_score': impact_score
            })
        
        return pd.DataFrame(rankings).sort_values('impact_score', ascending=False)


# Convenience functions
def bias_pnl_impact(df: pd.DataFrame, biases: List[str] = None) -> pd.DataFrame:
    """Legacy function - Calculate basic impact statistics for each bias feature on PnL."""
    analyzer = BiasPnLAnalyzer()
    return analyzer.calculate_bias_pnl_correlation(df, biases)


def analyze_bias_pnl_impact(df: pd.DataFrame) -> Dict:
    """
    Comprehensive bias-to-PnL impact analysis.
    
    Returns dictionary with multiple analysis results.
    """
    analyzer = BiasPnLAnalyzer()
    
    return {
        'correlation_analysis': analyzer.calculate_bias_pnl_correlation(df),
        'expected_pnl_impact': analyzer.calculate_expected_pnl_impact(df),
        'segment_analysis': analyzer.bias_segmentation_analysis(df),
        'per_bias_impact': analyzer.per_bias_pnl_impact(df),
        'bias_drivers': analyzer.identify_bias_pnl_drivers(df)
    }


if __name__ == "__main__":
    # Example usage
    df = pd.read_csv("engineered_trades.csv")
    
    analyzer = BiasPnLAnalyzer()
    
    print("=" * 80)
    print("BIAS-TO-PnL IMPACT ANALYSIS")
    print("=" * 80)
    
    print("\n1. CORRELATION WITH PnL:")
    corr = analyzer.calculate_bias_pnl_correlation(df)
    print(corr)
    
    print("\n2. EXPECTED PnL IMPACT BY BIAS LEVEL:")
    impact = analyzer.calculate_expected_pnl_impact(df)
    print(impact)
    
    print("\n3. PnL BY BIAS SEGMENT:")
    segment = analyzer.bias_segmentation_analysis(df)
    print(segment)
    
    print("\n4. PER-BIAS PnL IMPACT SUMMARY:")
    summary = analyzer.per_bias_pnl_impact(df)
    print(summary)
    
    print("\n5. BIAS IMPACT RANKINGS:")
    drivers = analyzer.identify_bias_pnl_drivers(df)
    print(drivers)
