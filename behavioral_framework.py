"""
Comprehensive Behavioral Analysis Framework Orchestrator

Integrates all 5 modules:
1. Cognitive Bias Scoring
2. Behavioral Archetype Classification
3. State Transition Detection
4. Bias-to-PnL Impact Analysis
5. Intervention Impact Measurement

Provides single entry point for complete behavioral analysis pipeline.
"""

import pandas as pd
import numpy as np
from typing import Dict
import warnings

warnings.filterwarnings('ignore')

from cognitive_bias_scoring import CognitiveBiasScorer, add_cognitive_biases
from behavioural_state_transition import StateTransitionDetector, add_state_transitions
from archetype_classification import ArchetypeClassifier, classify_archetypes
from bias_analysis import BiasPnLAnalyzer, analyze_bias_pnl_impact
from intervention_analysis import InterventionImpactAnalyzer, analyze_all_interventions


class BehavioralAnalysisFramework:
    """
    Complete behavioral analysis orchestrator.
    
    Provides end-to-end pipeline for:
    - Computing cognitive biases
    - Classifying behavioral archetypes
    - Detecting state transitions
    - Analyzing PnL impact
    - Measuring intervention effectiveness
    """
    
    def __init__(self):
        self.bias_scorer = CognitiveBiasScorer(lookback_window=10)
        self.state_detector = StateTransitionDetector(window=5)
        self.archetype_classifier = ArchetypeClassifier(strategy='hybrid')
        self.bias_analyzer = BiasPnLAnalyzer()
        self.intervention_analyzer = InterventionImpactAnalyzer()
    
    # ========================= PHASE 1: BIAS SCORING =========================
    
    def compute_cognitive_biases(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Step 1: Compute all 5 cognitive bias metrics.
        
        Adds columns:
        - loss_aversion [0-100]
        - overconfidence_score [0-100]
        - recency_bias [0-100]
        - anchoring_bias [0-100]
        - impulse_trading_score [0-100]
        - overall_bias_score [0-100]
        """
        return self.bias_scorer.score_trader_biases(df)
    
    # ========================= PHASE 2: STATE DETECTION =========================
    
    def detect_behavioral_states(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Step 2: Detect behavioral states and transitions.
        
        Adds columns:
        - behavioral_state (Stable/Escalation/Bias Dominance/Breakdown)
        - state_transition (e.g., "Stable->Escalation")
        - transition_type (NO_CHANGE/DETERIORATION/RECOVERY)
        """
        df = self.state_detector.detect_states(df)
        df = self.state_detector.detect_transitions(df)
        return df
    
    # ========================= PHASE 3: ARCHETYPE CLASSIFICATION =========================
    
    def classify_trader_archetypes(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Step 3: Classify traders into behavioral archetypes.
        
        Adds columns:
        - archetype (Disciplined/Emotional Reactor/Loss Escalator/Volatility Sensitive/Overconfident Risk Taker)
        - archetype_confidence [0-1]
        """
        return self.archetype_classifier.classify_hybrid(df)
    
    # ========================= PHASE 4: PnL IMPACT ANALYSIS =========================
    
    def analyze_bias_pnl_impact(self, df: pd.DataFrame) -> Dict:
        """
        Step 4: Quantify how biases impact PnL.
        
        Returns dictionary with:
        - correlation_analysis: Correlation between biases and PnL
        - expected_pnl_impact: Expected PnL loss at different bias levels
        - segment_analysis: PnL by bias magnitude segment
        - per_bias_impact: Summary of each bias's impact
        - bias_drivers: Ranking of biases by impact strength
        """
        return analyze_bias_pnl_impact(df)
    
    # ========================= PHASE 5: INTERVENTION ANALYSIS =========================
    
    def measure_intervention_impact(self, 
                                   df: pd.DataFrame,
                                   interventions_df: pd.DataFrame) -> Dict:
        """
        Step 5: Measure effectiveness of behavioral interventions.
        
        Returns dictionary with:
        - drift_reduction: Pre/post drift comparison
        - recovery_speed: How quickly traders recover
        - stability: Improved behavioral stability
        - bias_changes: Changes in bias scores
        - summary: Overall intervention success score
        """
        impact = self.intervention_analyzer.comprehensive_intervention_impact(df, interventions_df)
        impact['summary'] = self.intervention_analyzer.generate_impact_summary(df, interventions_df)
        return impact
    
    # ========================= COMPLETE PIPELINE =========================
    
    def full_analysis_pipeline(self, 
                              df: pd.DataFrame,
                              interventions_df: pd.DataFrame = None) -> Dict:
        """
        Execute complete behavioral analysis pipeline.
        
        Args:
            df: Trade data
            interventions_df: Optional intervention events
        
        Returns:
            Dictionary with:
            - processed_data: DataFrame with all features/classifications added
            - bias_analysis: Bias metrics output
            - state_analysis: State and transition analysis
            - archetype_analysis: Trader profiles
            - pnl_impact_analysis: Bias-to-PnL findings
            - intervention_analysis: Intervention effectiveness (if provided)
        """
        
        print("[1/5] Computing cognitive biases...")
        df = self.compute_cognitive_biases(df)
        
        print("[2/5] Detecting behavioral states...")
        df = self.detect_behavioral_states(df)
        
        print("[3/5] Classifying trader archetypes...")
        df = self.classify_trader_archetypes(df)
        
        print("[4/5] Analyzing bias-to-PnL impact...")
        pnl_impact = self.analyze_bias_pnl_impact(df)
        
        print("[5/5] Quantifying intervention impact...")
        intervention_impact = None
        if interventions_df is not None and not interventions_df.empty:
            intervention_impact = self.measure_intervention_impact(df, interventions_df)
        
        return {
            'processed_data': df,
            'bias_summary': self._create_bias_summary(df),
            'state_summary': self._create_state_summary(df),
            'archetype_summary': self._create_archetype_summary(df),
            'pnl_impact_analysis': pnl_impact,
            'intervention_analysis': intervention_impact
        }
    
    # ========================= SUMMARY GENERATORS =========================
    
    def _create_bias_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create bias statistics summary."""
        bias_cols = ['loss_aversion', 'overconfidence_score', 'recency_bias',
                     'anchoring_bias', 'impulse_trading_score', 'overall_bias_score']
        
        summary = []
        for col in bias_cols:
            if col in df.columns:
                summary.append({
                    'bias': col.replace('_', ' ').title(),
                    'mean': df[col].mean(),
                    'median': df[col].median(),
                    'std': df[col].std(),
                    'min': df[col].min(),
                    'max': df[col].max(),
                    'high_count': (df[col] > 70).sum(),
                    'high_pct': (df[col] > 70).sum() / len(df) * 100
                })
        
        return pd.DataFrame(summary)
    
    def _create_state_summary(self, df: pd.DataFrame) -> Dict:
        """Create state transition summary."""
        if 'behavioral_state' not in df.columns:
            return {}
        
        state_dist = df['behavioral_state'].value_counts().to_dict()
        transitions = df['state_transition'].value_counts().head(10).to_dict() if 'state_transition' in df.columns else {}
        
        return {
            'state_distribution': state_dist,
            'top_10_transitions': transitions,
            'critical_transitions': self.state_detector.identify_critical_transitions(df)
        }
    
    def _create_archetype_summary(self, df: pd.DataFrame) -> Dict:
        """Create archetype classification summary."""
        if 'archetype' not in df.columns:
            return {}
        
        arch_dist = df['archetype'].value_counts().to_dict()
        trader_profiles = self.archetype_classifier.get_trader_profiles(df)
        arch_stats = self.archetype_classifier.get_archetype_statistics(df)
        
        return {
            'archetype_distribution': arch_dist,
            'trader_profiles': trader_profiles,
            'archetype_statistics': arch_stats
        }
    
    # ========================= TRADER PROFILE GENERATION =========================
    
    def generate_trader_behavioral_report(self, df: pd.DataFrame, trader_id: int) -> Dict:
        """
        Generate comprehensive behavioral report for specific trader.
        
        Args:
            df: Processed DataFrame with all analyses
            trader_id: Trader ID to analyze
        
        Returns:
            Dictionary with trader profile, metrics, and recommendations
        """
        trader_df = df[df['trader_id'] == trader_id]
        
        if trader_df.empty:
            return {'error': f'Trader {trader_id} not found'}
        
        # Current metrics
        current_metrics = {
            'num_trades': len(trader_df),
            'avg_pnl': trader_df['pnl'].mean(),
            'win_rate': (trader_df['pnl'] > 0).sum() / len(trader_df),
            'total_pnl': trader_df['pnl'].sum(),
            'max_drawdown': trader_df[trader_df['pnl'] < 0]['pnl'].min() if (trader_df['pnl'] < 0).any() else 0
        }
        
        # Current biases
        bias_metrics = {
            'loss_aversion': trader_df['loss_aversion'].mean() if 'loss_aversion' in trader_df.columns else None,
            'overconfidence': trader_df['overconfidence_score'].mean() if 'overconfidence_score' in trader_df.columns else None,
            'recency_bias': trader_df['recency_bias'].mean() if 'recency_bias' in trader_df.columns else None,
            'anchoring_bias': trader_df['anchoring_bias'].mean() if 'anchoring_bias' in trader_df.columns else None,
            'impulse_trading': trader_df['impulse_trading_score'].mean() if 'impulse_trading_score' in trader_df.columns else None,
            'overall_bias': trader_df['overall_bias_score'].mean() if 'overall_bias_score' in trader_df.columns else None
        }
        
        # Archetype
        primary_archetype = trader_df['archetype'].mode()[0] if 'archetype' in trader_df.columns else 'Unknown'
        
        # State
        current_state = trader_df['behavioral_state'].iloc[-1] if 'behavioral_state' in trader_df.columns else 'Unknown'
        
        # Recent transitions
        recent_transitions = trader_df['state_transition'].tail(3).tolist() if 'state_transition' in trader_df.columns else []
        
        # Recommendations
        recommendations = self._generate_recommendations(bias_metrics, primary_archetype, current_state)
        
        return {
            'trader_id': trader_id,
            'current_metrics': current_metrics,
            'bias_metrics': bias_metrics,
            'primary_archetype': primary_archetype,
            'current_state': current_state,
            'recent_transitions': recent_transitions,
            'recommendations': recommendations
        }
    
    def _generate_recommendations(self, bias_metrics: Dict, archetype: str, state: str) -> list:
        """Generate behavioral improvement recommendations."""
        recommendations = []
        
        # State-based recommendations
        if state == 'Breakdown':
            recommendations.append('URGENT: Immediate intervention required. Trader showing severe loss of control.')
            recommendations.append('Consider position size reduction or temporary trading halt.')
        elif state == 'Bias Dominance':
            recommendations.append('High-priority coaching: Multiple biases dominating behavior.')
            recommendations.append('Focus on decision-making process and risk management rules.')
        elif state == 'Escalation':
            recommendations.append('Monitor closely. Early drift signals detected.')
            recommendations.append('Implement preventive coaching focused on identified biases.')
        
        # Bias-specific recommendations
        if bias_metrics.get('loss_aversion', 0) > 70:
            recommendations.append('Address Loss Aversion: Trader overly fear of losses. Work on accepting acceptable risks.')
        
        if bias_metrics.get('overconfidence', 0) > 70:
            recommendations.append('Address Overconfidence: Implement position size limits. Use systematic entry rules.')
        
        if bias_metrics.get('impulse_trading', 0) > 70:
            recommendations.append('Address Impulse Trading: Add cooling-off period after losses. Use trade checklists.')
        
        if bias_metrics.get('recency_bias', 0) > 70:
            recommendations.append('Address Recency Bias: Use longer-term performance metrics, not just last few trades.')
        
        # Archetype-specific recommendations
        if archetype == 'Loss Escalator':
            recommendations.append(f'{archetype}: Train on position sizing rules and stop-loss discipline.')
        elif archetype == 'Emotional Reactor':
            recommendations.append(f'{archetype}: Practice patience. Implement mandatory pause time before trades.')
        elif archetype == 'Overconfident Risk Taker':
            recommendations.append(f'{archetype}: Reduce leverage. Use pre-defined position size based on account size.')
        
        return recommendations if recommendations else ['Trader is performing within normal parameters.']


def create_behavioral_report(trade_data_path: str, 
                            interventions_path: str = None) -> Dict:
    """
    Generate complete behavioral analysis report from CSV files.
    
    Args:
        trade_data_path: Path to engineered trades CSV
        interventions_path: Path to interventions CSV (optional)
    
    Returns:
        Complete analysis results
    """
    # Load data
    print("Loading trade data...")
    df = pd.read_csv(trade_data_path)
    
    interventions_df = None
    if interventions_path:
        print("Loading interventions...")
        interventions_df = pd.read_csv(interventions_path)
    
    # Run pipeline
    framework = BehavioralAnalysisFramework()
    results = framework.full_analysis_pipeline(df, interventions_df)
    
    return results


if __name__ == "__main__":
    import sys
    
    # Example: python behavioral_framework.py engineered_trades.csv interventions.csv
    
    if len(sys.argv) < 2:
        print("Usage: python behavioral_framework.py <trade_data.csv> [interventions.csv]")
        sys.exit(1)
    
    trade_path = sys.argv[1]
    interv_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    print("=" * 80)
    print("COMPREHENSIVE BEHAVIORAL ANALYSIS FRAMEWORK")
    print("=" * 80)
    
    results = create_behavioral_report(trade_path, interv_path)
    
    # Summary outputs
    print("\n" + "=" * 80)
    print("COGNITIVE BIAS SUMMARY")
    print("=" * 80)
    print(results['bias_summary'])
    
    print("\n" + "=" * 80)
    print("STATE DISTRIBUTION")
    print("=" * 80)
    if results['state_summary']:
        print(results['state_summary'].get('state_distribution'))
    
    print("\n" + "=" * 80)
    print("ARCHETYPE DISTRIBUTION")
    print("=" * 80)
    if results['archetype_summary']:
        print(results['archetype_summary'].get('archetype_distribution'))
    
    print("\n" + "=" * 80)
    print("PnL IMPACT ANALYSIS")
    print("=" * 80)
    if results['pnl_impact_analysis']:
        print("Bias PnL Drivers:")
        print(results['pnl_impact_analysis']['bias_drivers'])
    
    # Save processed data
    output_path = trade_path.replace('.csv', '_with_behavioral_analysis.csv')
    results['processed_data'].to_csv(output_path, index=False)
    print(f"\nProcessed data saved to: {output_path}")
