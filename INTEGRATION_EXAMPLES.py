"""
Integration Guide: Using Behavioral Framework with Existing Systems

Shows how to integrate the 5-module behavioral framework into:
- Dashboard application
- Model training pipeline
- Risk monitoring systems
- Trader coaching programs
"""

# ============================================================================
# INTEGRATION 1: Dashboard Enhancement
# ============================================================================

"""
File: dashboard_app.py enhancement

Add behavioral insights to existing dashboard
"""

from behavioral_framework import BehavioralAnalysisFramework
import pandas as pd

def add_behavioral_insights(trader_id: int) -> dict:
    """
    Provide behavioral insights for dashboard trader view
    
    Integrates with existing dashboard_app.py
    """
    # Load data
    df = pd.read_csv("engineered_trades.csv")
    
    framework = BehavioralAnalysisFramework()
    results = framework.full_analysis_pipeline(df)
    
    # Get trader report
    report = framework.generate_trader_behavioral_report(
        results['processed_data'], trader_id
    )
    
    return {
        'trader_id': trader_id,
        'archetype': report['primary_archetype'],
        'behavioral_state': report['current_state'],
        'overall_bias': report['bias_metrics']['overall_bias'],
        'bias_breakdown': {
            'loss_aversion': report['bias_metrics']['loss_aversion'],
            'overconfidence': report['bias_metrics']['overconfidence'],
            'recency_bias': report['bias_metrics']['recency_bias'],
            'anchoring': report['bias_metrics']['anchoring_bias'],
            'impulse_trading': report['bias_metrics']['impulse_trading']
        },
        'performance_metrics': report['current_metrics'],
        'risk_level': _calculate_risk_level(report),
        'action_items': report['recommendations']
    }

def _calculate_risk_level(report):
    """Convert behavioral metrics to risk level"""
    bias = report['bias_metrics']['overall_bias']
    state = report['current_state']
    
    if state == 'Breakdown' or bias > 80:
        return 'CRITICAL'
    elif state == 'Bias Dominance' or bias > 65:
        return 'HIGH'
    elif state == 'Escalation' or bias > 45:
        return 'MEDIUM'
    else:
        return 'LOW'

# Usage in dashboard
def generate_dashboard_content(trader_id):
    """
    Enhanced dashboard content with behavioral insights
    """
    insights = add_behavioral_insights(trader_id)
    
    # Dashboard widget 1: Behavioral Summary
    behavioral_summary = f"""
    BEHAVIORAL PROFILE - Trader {trader_id}
    
    Archetype: {insights['archetype']}
    Current State: {insights['behavioral_state']}
    Overall Bias Score: {insights['overall_bias']:.0f}/100
    Risk Level: {insights['risk_level']}
    
    Key Biases:
    - Loss Aversion: {insights['bias_breakdown']['loss_aversion']:.0f}/100
    - Overconfidence: {insights['bias_breakdown']['overconfidence']:.0f}/100
    - Impulse Trading: {insights['bias_breakdown']['impulse_trading']:.0f}/100
    
    Recommendations:
    """
    for rec in insights['action_items']:
        behavioral_summary += f"\n  • {rec}"
    
    return behavioral_summary


# ============================================================================
# INTEGRATION 2: Model Training Pipeline
# ============================================================================

"""
Enhance model training with behavioral features
"""

def create_training_data_with_behaviors(raw_df: pd.DataFrame):
    """
    Create machine learning training data with behavioral features
    
    Used by model_training.py for improved predictions
    """
    framework = BehavioralAnalysisFramework()
    
    # Add all behavioral features
    print("Computing cognitive biases...")
    df = framework.compute_cognitive_biases(raw_df)
    
    print("Detecting behavioral states...")
    df = framework.detect_behavioral_states(df)
    
    print("Classifying archetypes...")
    df = framework.classify_trader_archetypes(df)
    
    # Create features for modeling
    feature_columns = [
        'loss_aversion',
        'overconfidence_score',
        'recency_bias',
        'anchoring_bias',
        'impulse_trading_score',
        'overall_bias_score',
        'behavioral_state',
        'archetype'
    ]
    
    # Encode categorical variables
    df['behavioral_state_encoded'] = pd.Categorical(
        df['behavioral_state'],
        categories=['Stable', 'Escalation', 'Bias Dominance', 'Breakdown'],
        ordered=True
    ).codes
    
    df['archetype_encoded'] = pd.Categorical(
        df['archetype'],
        categories=['Disciplined', 'Emotional Reactor', 'Loss Escalator',
                   'Volatility Sensitive', 'Overconfident Risk Taker']
    ).codes
    
    return df[[col for col in feature_columns if col in df.columns or 
              col.endswith('_encoded')] + ['irrational_trade_flag']]


# Integration with model_training.py
def train_improved_models(df):
    """
    Train XGBoost and LSTM models with behavioral features
    """
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.model_selection import train_test_split
    
    # Get training data with behavioral features
    X = create_training_data_with_behaviors(df)
    y = df['irrational_trade_flag']
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    # Train
    model = GradientBoostingClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    
    # Evaluate
    from evaluation_metrics import evaluate
    metrics = evaluate(model, X_test, y_test)
    
    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': X.columns,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("Feature Importance (Top 10):")
    print(feature_importance.head(10))
    
    return model, metrics


# ============================================================================
# INTEGRATION 3: Risk Monitoring System
# ============================================================================

"""
Real-time behavioral risk monitoring
"""

class BehavioralRiskMonitor:
    """
    Continuous behavioral risk monitoring for active traders
    """
    
    def __init__(self, alert_thresholds=None):
        """
        Initialize monitor with alert thresholds
        """
        self.framework = BehavioralAnalysisFramework()
        self.thresholds = alert_thresholds or {
            'breakdown': 70,        # Drift score > 70
            'bias_dominance': 50,   # Drift score > 50
            'escalation': 30,       # Drift score > 30
            'loss_aversion_high': 70,
            'impulse_trading_high': 70,
            'loss_streak_max': 5
        }
        self.alerts = []
    
    def monitor_trader(self, trader_df: pd.DataFrame, trader_id: int):
        """
        Monitor single trader for behavioral risks
        
        Returns list of alerts if thresholds exceeded
        """
        trader_alerts = []
        
        # Get latest trade
        latest = trader_df.iloc[-1]
        
        # Check drift
        drift = latest.get('rolling_drift_score', latest.get('behavioural_drift_score', 0))
        if drift > self.thresholds['breakdown']:
            trader_alerts.append({
                'level': 'CRITICAL',
                'type': 'BREAKDOWN',
                'message': f'Trader {trader_id}: Behavioral breakdown detected (drift={drift:.0f})',
                'trader_id': trader_id,
                'metric': 'rolling_drift_score',
                'value': drift,
                'threshold': self.thresholds['breakdown']
            })
        elif drift > self.thresholds['bias_dominance']:
            trader_alerts.append({
                'level': 'HIGH',
                'type': 'BIAS_DOMINANCE',
                'message': f'Trader {trader_id}: Multiple biases dominating (drift={drift:.0f})',
                'trader_id': trader_id,
                'metric': 'rolling_drift_score',
                'value': drift
            })
        
        # Check specific biases
        if latest.get('loss_aversion', 0) > self.thresholds['loss_aversion_high']:
            trader_alerts.append({
                'level': 'MEDIUM',
                'type': 'HIGH_LOSS_AVERSION',
                'message': f'Trader {trader_id}: High loss aversion detected',
                'trader_id': trader_id,
                'metric': 'loss_aversion',
                'value': latest['loss_aversion']
            })
        
        if latest.get('impulse_trading_score', 0) > self.thresholds['impulse_trading_high']:
            trader_alerts.append({
                'level': 'MEDIUM',
                'type': 'IMPULSE_TRADING',
                'message': f'Trader {trader_id}: High impulse trading score detected',
                'trader_id': trader_id,
                'metric': 'impulse_trading_score',
                'value': latest['impulse_trading_score']
            })
        
        # Check loss streak
        if latest.get('loss_streak', 0) >= self.thresholds['loss_streak_max']:
            trader_alerts.append({
                'level': 'MEDIUM',
                'type': 'LOSS_STREAK',
                'message': f"Trader {trader_id}: High loss streak ({int(latest['loss_streak'])} trades)",
                'trader_id': trader_id,
                'metric': 'loss_streak',
                'value': latest['loss_streak']
            })
        
        self.alerts.extend(trader_alerts)
        return trader_alerts
    
    def get_critical_alerts(self):
        """Get all critical and high-level alerts"""
        return [a for a in self.alerts if a['level'] in ['CRITICAL', 'HIGH']]
    
    def generate_alert_report(self):
        """Generate comprehensive alert report"""
        report = {
            'total_alerts': len(self.alerts),
            'critical_alerts': len(self.get_critical_alerts()),
            'by_level': {
                'CRITICAL': len([a for a in self.alerts if a['level'] == 'CRITICAL']),
                'HIGH': len([a for a in self.alerts if a['level'] == 'HIGH']),
                'MEDIUM': len([a for a in self.alerts if a['level'] == 'MEDIUM'])
            },
            'alerts': self.alerts
        }
        return report

# Usage
def setup_risk_monitoring(all_trades_df):
    """
    Setup and run behavioral risk monitoring
    """
    monitor = BehavioralRiskMonitor()
    
    # Monitor each trader
    for trader_id in all_trades_df['trader_id'].unique():
        trader_df = all_trades_df[all_trades_df['trader_id'] == trader_id]
        trader_alerts = monitor.monitor_trader(trader_df, trader_id)
        
        if trader_alerts:
            for alert in trader_alerts:
                print(f"🚨 [{alert['level']}] {alert['message']}")
    
    # Report
    report = monitor.generate_alert_report()
    return report


# ============================================================================
# INTEGRATION 4: Behavioral Coaching Program
# ============================================================================

"""
Structure behavioral coaching based on profiles
"""

class BehavioralCoachingProgram:
    """
    Personalized coaching recommendations based on behavioral profile
    """
    
    def __init__(self):
        self.framework = BehavioralAnalysisFramework()
    
    def create_coaching_plan(self, trader_id: int, df: pd.DataFrame, duration_weeks: int = 4):
        """
        Create personalized coaching plan for trader
        """
        report = self.framework.generate_trader_behavioral_report(df, trader_id)
        archetype = report['primary_archetype']
        state = report['current_state']
        biases = report['bias_metrics']
        
        coaching_plan = {
            'trader_id': trader_id,
            'start_date': pd.Timestamp.now(),
            'duration_weeks': duration_weeks,
            'archetype': archetype,
            'current_state': state,
            'focus_areas': self._identify_focus_areas(biases, archetype),
            'weekly_sessions': self._create_session_plan(biases, archetype, duration_weeks),
            'success_metrics': self._define_success_metrics(report),
            'resources': self._recommend_resources(archetype, biases)
        }
        
        return coaching_plan
    
    def _identify_focus_areas(self, biases, archetype):
        """Identify coaching focus areas"""
        focus = []
        
        if biases['loss_aversion'] > 70:
            focus.append('Loss Aversion - Risk Management Reframing')
        if biases['overconfidence'] > 70:
            focus.append('Overconfidence - Humility in Position Sizing')
        if biases['impulse_trading'] > 70:
            focus.append('Impulse Control - Pre-Trade Checklists')
        
        if archetype == 'Loss Escalator':
            focus.append('Stop Loss Discipline')
        elif archetype == 'Emotional Reactor':
            focus.append('Decision Process Patience')
        elif archetype == 'Overconfident Risk Taker':
            focus.append('Position Sizing Rules')
        
        return focus
    
    def _create_session_plan(self, biases, archetype, weeks):
        """Create weekly coaching session plan"""
        sessions = []
        
        session_topics = {
            'Week 1': 'Behavioral Awareness & Self-Assessment',
            'Week 2': 'Cognitive Bias Deep Dive',
            'Week 3': 'Decision-Making Framework Development',
            'Week 4': 'Progress Review & Sustainability Planning'
        }
        
        for week in range(1, weeks + 1):
            week_name = f'Week {week}'
            sessions.append({
                'week': week,
                'topic': session_topics.get(week_name, 'Progress Check-in'),
                'objectives': [
                    'Review bias metrics',
                    'Practice behavioral techniques',
                    'Analyze trade decisions'
                ]
            })
        
        return sessions
    
    def _define_success_metrics(self, report):
        """Define measurable success criteria"""
        baseline_bias = report['bias_metrics']['overall_bias']
        baseline_pnl = report['current_metrics']['avg_pnl']
        
        return {
            'bias_reduction_target': baseline_bias * 0.7,  # 30% reduction
            'pnl_improvement_target': baseline_pnl * 1.25,  # 25% improvement
            'state_improvement_target': 'Escalation',  # Move toward better state
            'consistency_target': 0.85  # Consistent adherence to rules
        }
    
    def _recommend_resources(self, archetype, biases):
        """Recommend learning/practice resources"""
        resources = []
        
        if archetype == 'Loss Escalator':
            resources.extend([
                'Kelly Criterion Calculator Tool',
                'Position Sizing Framework',
                'Stop Loss Decision Rules'
            ])
        
        if biases['impulse_trading'] > 70:
            resources.extend([
                'Pre-Trade Checklist Template',
                'Trade Journal Template',
                'Cooling-Off Period Timer'
            ])
        
        resources.extend([
            'Behavioral Finance Reference',
            'Weekly Performance Analytics',
            'Peer Comparison Dashboard'
        ])
        
        return resources


# ============================================================================
# INTEGRATION 5: Reporting & Analytics
# ============================================================================

"""
Create behavioral reports and analytics
"""

def generate_behavioral_report_for_management(df, interventions_df=None):
    """
    Generate executive summary report on behavioral patterns
    """
    framework = BehavioralAnalysisFramework()
    results = framework.full_analysis_pipeline(df, interventions_df)
    
    report = {
        'executive_summary': {
            'total_traders': df['trader_id'].nunique(),
            'total_trades': len(df),
            'avg_overall_bias': results['processed_data']['overall_bias_score'].mean(),
            'traders_at_risk': len(
                results['processed_data'][
                    results['processed_data']['behavioral_state'].isin(['Bias Dominance', 'Breakdown'])
                ]['trader_id'].unique()
            )
        },
        'archetype_distribution': results['archetype_summary']['archetype_distribution'],
        'state_distribution': results['state_summary']['state_distribution'],
        'performance_by_archetype': results['archetype_summary']['archetype_statistics'],
        'pnl_impact': results['pnl_impact_analysis']['bias_drivers'],
        'intervention_effectiveness': (
            results['intervention_analysis']['summary'] 
            if results['intervention_analysis'] else None
        )
    }
    
    return report


# ============================================================================
# Example: Complete Integration Flow
# ============================================================================

if __name__ == "__main__":
    import pandas as pd
    
    # Load data
    df = pd.read_csv("engineered_trades.csv")
    
    print("=" * 80)
    print("BEHAVIORAL FRAMEWORK INTEGRATION EXAMPLE")
    print("=" * 80)
    
    # 1. Dashboard integration
    print("\n[1] Dashboard Integration:")
    dashboard_content = generate_dashboard_content(trader_id=1)
    print(dashboard_content)
    
    # 2. Risk monitoring
    print("\n[2] Risk Monitoring:")
    alert_report = setup_risk_monitoring(df.head(1000))
    print(f"Total Alerts: {alert_report['total_alerts']}")
    print(f"Critical: {alert_report['by_level']['CRITICAL']}")
    print(f"High: {alert_report['by_level']['HIGH']}")
    
    # 3. Coaching program
    print("\n[3] Coaching Program:")
    coach = BehavioralCoachingProgram()
    plan = coach.create_coaching_plan(1, df)
    print(f"Coach Plan for Trader {plan['trader_id']}:")
    print(f"  Archetype: {plan['archetype']}")
    print(f"  Focus Areas: {', '.join(plan['focus_areas'][:3])}")
    
    # 4. Management report
    print("\n[4] Management Report:")
    mgmt_report = generate_behavioral_report_for_management(df)
    print(f"Total Traders: {mgmt_report['executive_summary']['total_traders']}")
    print(f"Avg Bias Score: {mgmt_report['executive_summary']['avg_overall_bias']:.0f}/100")
    print(f"Traders at Risk: {mgmt_report['executive_summary']['traders_at_risk']}")
    
    print("\n✓ All integrations operational")
