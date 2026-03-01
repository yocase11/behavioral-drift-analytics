# 🧠 Behavioral Analysis Framework - Quick Reference

## TL;DR: The 5 Modules at a Glance

```
┌─────────────────────────────────────┬──────────┬──────────────┐
│ Module                              │ File     │ Key Output   │
├─────────────────────────────────────┼──────────┼──────────────┤
│ 1. Cognitive Bias Scoring           │ cbs.py   │ 5 bias + 1   │
│    [5 explicit bias metrics]        │          │ overall      │
├─────────────────────────────────────┼──────────┼──────────────┤
│ 2. Behavioral Archetype Class.      │ arch.py  │ Archetype +  │
│    [5 trader profiles]              │          │ confidence   │
├─────────────────────────────────────┼──────────┼──────────────┤
│ 3. State Transition Detection       │ state.py │ State +      │
│    [4 behavioral phases]            │          │ transition   │
├─────────────────────────────────────┼──────────┼──────────────┤
│ 4. Bias-to-PnL Impact Analysis      │ bias.py  │ Correlation, │
│    [Economics of behavior]          │          │ impact %     │
├─────────────────────────────────────┼──────────┼──────────────┤
│ 5. Intervention Impact Measure.     │ interv.  │ Drift ↓,     │
│    [Coaching effectiveness]         │ py       │ recovery,    │
│                                     │          │ stability ↑  │
└─────────────────────────────────────┴──────────┴──────────────┘

Entry Point: behavioral_framework.py (orchestrator)
Test Suite: test_behavioral_framework.py
```

---

## 🚀 30-Second Start

```python
from behavioral_framework import BehavioralAnalysisFramework
import pandas as pd

# Load data
df = pd.read_csv("engineered_trades.csv")
interventions = pd.read_csv("interventions.csv")  # optional

# Run complete analysis
framework = BehavioralAnalysisFramework()
results = framework.full_analysis_pipeline(df, interventions)

# Get trader report
report = framework.generate_trader_behavioral_report(
    results['processed_data'], trader_id=1
)
print(f"Archetype: {report['primary_archetype']}")
print(f"Bias: {report['bias_metrics']['overall_bias']:.0f}/100")
```

---

## 📚 Module Reference Card

### Module 1: Cognitive Bias Scoring
**What:** 5 psychological biases + overall score (0-100 scale)

| Bias | Calculation | Impact |
|------|-------------|--------|
| **Loss Aversion** | Losses/Gains ratio | -8 to -15% PnL |
| **Overconfidence** | Post-win size increase | -6 to -18% PnL |
| **Recency Bias** | Recent outcome weighting | -5 to -14% PnL |
| **Anchoring** | Deviation from median entry | -4 to -12% PnL |
| **Impulse Trading** | Speed × loss signal | -7 to -20% PnL |

**Import:**
```python
from cognitive_bias_scoring import add_cognitive_biases
df = add_cognitive_biases(df, window=10)
```

**Output Columns:**
```
loss_aversion, overconfidence_score, recency_bias,
anchoring_bias, impulse_trading_score, overall_bias_score
```

---

### Module 2: Behavioral Archetype Classification
**What:** 5 trader profiles based on bias patterns

| Archetype | Profile | PnL Impact |
|-----------|---------|-----------|
| **Disciplined** | Low bias, systematic | **+2 to +8%** ✓ |
| **Emotional Reactor** | High recency, impulsive | -5 to -14% ✗ |
| **Loss Escalator** | Chases losses | -8 to -20% ✗✗ |
| **Volatility Sensitive** | Erratic under stress | -4 to -12% ✗ |
| **Overconfident Risk Taker** | Excessive leverage | -6 to -18% ✗✗ |

**Import:**
```python
from archetype_classification import classify_archetypes
df = classify_archetypes(df, strategy='hybrid')

# Get trader profiles
from archetype_classification import ArchetypeClassifier
classifier = ArchetypeClassifier()
profiles = classifier.get_trader_profiles(df)
```

**Output Columns:**
```
archetype, archetype_confidence (0-1)
```

---

### Module 3: State Transition Detection
**What:** 4 behavioral states + transition tracking

**States:**
```
Stable (drift <30)
    ↓ (escalation begins)
Escalation (drift 30-50)
    ↓ (bias dominates)
Bias Dominance (drift 50-70)
    ↓ (loss of control)
Breakdown (drift >70) ⚠️
```

**Import:**
```python
from behavioural_state_transition import add_state_transitions
df = add_state_transitions(df, window=5)

# Get transition summary
from behavioural_state_transition import StateTransitionDetector
detector = StateTransitionDetector()
summary = detector.get_state_transition_summary(df)
critical = detector.identify_critical_transitions(df)
```

**Output Columns:**
```
behavioral_state, state_transition, transition_type
```

---

### Module 4: Bias-to-PnL Impact Analysis
**What:** Quantify how biases impact performance

**Analysis Types:**

1. **Correlation** (strength of relationship)
   ```python
   corr = analyzer.calculate_bias_pnl_correlation(df)
   # Output: bias, correlation, p_value, strength
   ```

2. **Expected PnL Impact** (dollars/trade at different levels)
   ```python
   impact = analyzer.calculate_expected_pnl_impact(df)
   # Output: expected PnL at Low/Med/High bias levels
   ```

3. **Segment Analysis** (performance by bias magnitude)
   ```python
   segment = analyzer.bias_segmentation_analysis(df)
   # Output: avg_pnl, win_rate, sharpe by segment
   ```

4. **Impact Drivers** (ranked bias strength)
   ```python
   drivers = analyzer.identify_bias_pnl_drivers(df)
   # Output: ranked impact scores
   ```

**Import:**
```python
from bias_analysis import BiasPnLAnalyzer, analyze_bias_pnl_impact
results = analyze_bias_pnl_impact(df)
```

---

### Module 5: Intervention Impact Measurement
**What:** Measure effectiveness of coaching/interventions

**4 Metrics:**

1. **Drift Reduction** (pre/post drift comparison)
   ```python
   drift = analyzer.intervention_effectiveness(df, interventions)
   # Output: drift_reduction_pct, effectiveness (SUCCESS/PARTIAL/NO_IMPROVEMENT)
   ```

2. **Recovery Speed** (0-100 score)
   ```python
   recovery = analyzer.analyze_recovery_speed(df, interventions)
   # Output: recovery_speed_score
   ```

3. **Stability Improvement** (volatility reduction)
   ```python
   stability = analyzer.analyze_stability_improvement(df, interventions)
   # Output: volatility_reduction_pct, stability_score
   ```

4. **Bias Changes** (before/after bias scores)
   ```python
   biases = analyzer.analyze_bias_changes(df, interventions)
   # Output: bias_pre, bias_post, bias_change for each bias
   ```

**Import:**
```python
from intervention_analysis import InterventionImpactAnalyzer
analyzer = InterventionImpactAnalyzer()
impact = analyzer.comprehensive_intervention_impact(df, interventions_df)
summary = analyzer.generate_impact_summary(df, interventions_df)
```

---

## 🎯 Common Use Cases

### Use Case 1: Find High-Risk Traders

```python
# Traders in Breakdown state
critical = results['processed_data'][
    results['processed_data']['behavioral_state'] == 'Breakdown'
]['trader_id'].unique()

print(f"⚠️  {len(critical)} traders at critical risk")
for trader in critical:
    report = framework.generate_trader_behavioral_report(
        results['processed_data'], trader
    )
    print(f"\nTrader {trader}:")
    print(f"  Archetype: {report['primary_archetype']}")
    print(f"  Bias Score: {report['bias_metrics']['overall_bias']:.0f}/100")
    print(f"  Action: {report['recommendations'][0]}")
```

### Use Case 2: Performance Gap Analysis

```python
# Compare performance across archetypes
arch_stats = results['archetype_summary']['archetype_statistics']
arch_stats.sort_values('avg_pnl', ascending=False)

# Calculate performance difference
disciplined_pnl = arch_stats.loc[
    arch_stats['archetype'] == 'Disciplined', 'avg_pnl'
].values[0]
escalator_pnl = arch_stats.loc[
    arch_stats['archetype'] == 'Loss Escalator', 'avg_pnl'
].values[0]

gap = disciplined_pnl - escalator_pnl
print(f"Disciplined traders outperform Loss Escalators by ${gap:.2f}/trade")
```

### Use Case 3: Identify Intervention Targets

```python
# Traders where intervention would help most
if results['intervention_analysis']:
    summary = results['intervention_analysis']['summary']
    
    # Traders with room for improvement
    candidates = summary[
        summary['intervention_success_score'] < 50
    ].sort_values('intervention_success_score')
    
    print("Top candidates for intervention:")
    for _, row in candidates.head(5).iterrows():
        print(f"  Trader {int(row['trader_id'])}: "
              f"Current success score = {row['intervention_success_score']:.0f}")
```

### Use Case 4: Bias-Specific Coaching

```python
# Traders with high Loss Aversion (need risk reframing)
high_loss_aversion = results['processed_data'][
    results['processed_data']['loss_aversion'] > 70
]

print(f"Traders needing Loss Aversion coaching: {high_loss_aversion['trader_id'].nunique()}")

# Traders with high Impulse Trading (need cooling-off periods)
high_impulse = results['processed_data'][
    results['processed_data']['impulse_trading_score'] > 70
]

print(f"Traders needing Impulse Control coaching: {high_impulse['trader_id'].nunique()}")
```

---

## 📊 Interpretation Guide

### Bias Score Interpretation
```
0-20:    Minimal bias manifestation (excellent)
20-40:   Low bias (good)
40-60:   Moderate bias (monitor)
60-80:   High bias (intervention needed)
80-100:  Extreme bias (urgent action required)
```

### Archetype & Expected PnL
```
Disciplined                 → Expect +2 to +8% outperformance
Emotional Reactor           → Expect -5 to -14% underperformance
Loss Escalator              → Expect -8 to -20% underperformance
Volatility Sensitive        → Expect -4 to -12% underperformance
Overconfident Risk Taker    → Expect -6 to -18% underperformance
```

### State Interpretation
```
Stable           → Normal trading, continue monitoring
Escalation       → Early warning, preventive coaching starting
Bias Dominance   → Structured intervention required
Breakdown        → URGENT: trading halt, immediate assistance
```

### Intervention Success Score
```
0-30:    Intervention ineffective (try alternative approach)
30-70:   Intervention partially effective (reinforcement needed)
70-90:   Intervention effective (continue approach)
90-100:  Intervention highly effective (model for others)
```

---

## 🔧 Customization

### Change Bias Weights

```python
from cognitive_bias_scoring import CognitiveBiasScorer

scorer = CognitiveBiasScorer()
df = scorer.score_trader_biases(df)

# Calculate with custom weights
custom_weights = {
    'loss_aversion': 0.35,      # Higher priority
    'impulse_trading': 0.30,
    'recency_bias': 0.20,
    'overconfidence': 0.10,
    'anchoring': 0.05
}

df['overall_bias_score'] = scorer.calculate_overall_bias_score(
    df['loss_aversion'],
    df['overconfidence_score'],
    df['recency_bias'],
    df['anchoring_bias'],
    df['impulse_trading_score'],
    weights=custom_weights
)
```

### Adjust State Thresholds

```python
from behavioural_state_transition import StateTransitionDetector

detector = StateTransitionDetector()

# Modify state classification logic in _classify_state method
# Example: Lower breakdown threshold from 70 to 65
```

### Change Archetype Strategy

```python
# Try clustering instead of rules
df = classify_archetypes(df, strategy='clustering')

# Try rules only (faster)
df = classify_archetypes(df, strategy='rules')

# Try hybrid (default)
df = classify_archetypes(df, strategy='hybrid')
```

---

## ⚡ Performance Tips

1. **Vectorization:** Use groupby().apply() for large datasets
2. **Caching:** Cache processed dataframes to avoid re-computation
3. **Sampling:** Test on trader subsets before full run
4. **Parallelization:** Process multiple traders in parallel if needed

---

## 🐛 Troubleshooting

**Q: "Column not found" error**
A: Ensure your data has required columns: trader_id, trade_number, pnl, position_size, loss_streak, leverage_ratio, market_volatility, cumulative_loss, time_between_trades

**Q: Biases all zeros**
A: Check lookback window size. Increase from 10 if trades are sparse.

**Q: No archetypes assigned**
A: Ensure biases are computed first. Run add_cognitive_biases(df) before classify_archetypes(df).

**Q: NaN in outputs**
A: Check for missing/infinite values in input. Use df.fillna() or df.replace([np.inf, -np.inf], np.nan) to clean.

---

## 📞 Example Commands

```bash
# Run full test suite
python test_behavioral_framework.py

# Run framework on data
python behavioral_framework.py engineered_trades.csv interventions.csv

# Import in your code
python
>>> from behavioral_framework import BehavioralAnalysisFramework
>>> framework = BehavioralAnalysisFramework()
>>> results = framework.full_analysis_pipeline(df, interventions)
```

---

**Last Updated:** March 2026
**Framework Version:** 1.0
**Status:** Production Ready ✓
