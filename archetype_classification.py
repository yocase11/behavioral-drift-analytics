"""
Behavioral Archetype Classification

Classifies traders into 5 distinct behavioral profiles:
1. Disciplined - Low bias, stable decisions, risk-controlled
2. Emotional Reactor - High recency bias, impulsive responses
3. Loss Escalator - Chases losses, risk escalation after drawdowns
4. Volatility Sensitive - Overreacts to market stress, reduces/increases sizes erratically
5. Overconfident Risk Taker - Excessive leverage, size increases after wins
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


class ArchetypeClassifier:
    """
    Classifies traders into behavioral archetypes using rule-based and clustering methods.
    """
    
    def __init__(self, strategy: str = 'hybrid'):
        """
        Initialize classifier.
        
        Args:
            strategy: 'rules' (rule-based), 'clustering' (KMeans), or 'hybrid' (both)
        """
        self.strategy = strategy
    
    # ========================= ARCHETYPE PROFILES =========================
    
    ARCHETYPE_PROFILES = {
        'Disciplined': {
            'description': 'Low bias, stable decisions, risk-controlled',
            'characteristics': [
                'Overall Bias Score < 40',
                'Consistent position sizing',
                'Low leverage escalation',
                'Limited loss streaks',
                'High win rate relative to peers'
            ],
            'pnl_impact': '+2 to +8%'
        },
        'Emotional Reactor': {
            'description': 'High recency bias, impulsive responses to recent outcomes',
            'characteristics': [
                'Recency Bias > 70',
                'Impulsive Trading Score > 60',
                'Rapid strategy shifts',
                'Time between trades < 60 sec average',
                'Overweight recent PnL in decisions'
            ],
            'pnl_impact': '-5 to -14%'
        },
        'Loss Escalator': {
            'description': 'Chases losses, escalates risk after drawdowns',
            'characteristics': [
                'Loss Aversion > 60',
                'Loss Chasing Index > 1.5',
                'Frequent loss streaks (>3)',
                'Leverage increases after losses',
                'Averaging down behavior'
            ],
            'pnl_impact': '-8 to -20%'
        },
        'Volatility Sensitive': {
            'description': 'Overreacts to market stress, erratic risk adjustments',
            'characteristics': [
                'Volatility Sensitivity > percentile_75',
                'High position size variance',
                'Risk escalation under stress',
                'Behavioral drift > 50',
                'Inconsistent risk levels'
            ],
            'pnl_impact': '-4 to -12%'
        },
        'Overconfident Risk Taker': {
            'description': 'Excessive leverage, aggressive sizing after wins',
            'characteristics': [
                'Overconfidence Score > 65',
                'Leverage Ratio > market_avg',
                'Increasing position size after wins',
                'High risk_level_score (4-5)',
                'Low discipline in position management'
            ],
            'pnl_impact': '-6 to -18%'
        }
    }
    
    # ========================= RULE-BASED CLASSIFICATION =========================
    
    def classify_rule_based(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rule-based archetype classification using heuristic thresholds.
        
        Decision priority:
        1. Overconfident Risk Taker (high overconfidence + high leverage)
        2. Loss Escalator (high loss aversion + loss chasing)
        3. Emotional Reactor (high recency bias)
        4. Volatility Sensitive (high volatility sensitivity)
        5. Disciplined (default - low across all biases)
        
        Args:
            df: Trade data with bias metrics
        
        Returns:
            DataFrame with 'archetype' and 'archetype_confidence' columns
        """
        df = df.copy()
        archetypes = []
        confidences = []
        
        for _, row in df.iterrows():
            archetype, confidence = self._select_archetype_rule(row)
            archetypes.append(archetype)
            confidences.append(confidence)
        
        df['archetype'] = archetypes
        df['archetype_confidence'] = confidences
        
        return df
    
    def _select_archetype_rule(self, row) -> Tuple[str, float]:
        """
        Select archetype for a single trade based on rules.
        
        Returns: (archetype_name, confidence_0_to_1)
        """
        # Extract metrics with defaults
        overconfidence = row.get('overconfidence_score', 30)
        leverage = row.get('leverage_ratio', 1.0)
        loss_aversion = row.get('loss_aversion', 30)
        loss_chasing = row.get('loss_chasing_index', 0)
        recency = row.get('recency_bias', 30)
        volatility_sens = row.get('volatility_sensitivity', 0)
        impulse = row.get('impulse_trading_score', 30)
        overall_bias = row.get('overall_bias_score', 50)
        
        # Rule 1: Overconfident Risk Taker
        if overconfidence > 65 and leverage > 1.5:
            confidence = min(1.0, (overconfidence / 100) + (leverage / 3))
            return 'Overconfident Risk Taker', confidence
        
        # Rule 2: Loss Escalator
        if loss_aversion > 60 and loss_chasing > 1.5:
            confidence = min(1.0, (loss_aversion / 100) + (loss_chasing / 3))
            return 'Loss Escalator', confidence
        
        # Rule 3: Emotional Reactor
        if recency > 70 or impulse > 70:
            confidence = min(1.0, (recency / 100 + impulse / 100) / 2)
            return 'Emotional Reactor', confidence
        
        # Rule 4: Volatility Sensitive (high volatility sensitivity and drift)
        drift = row.get('rolling_drift_score', row.get('behavioural_drift_score', 50))
        if volatility_sens > 3 and drift > 50:
            confidence = min(1.0, (volatility_sens / 5) * 0.5 + (drift / 100) * 0.5)
            return 'Volatility Sensitive', confidence
        
        # Rule 5: Default to Disciplined (or second most likely)
        # Check if overall_bias is moderate
        if overall_bias < 40:
            confidence = 1.0 - (overall_bias / 100)
            return 'Disciplined', confidence
        else:
            # Could be multiple archetypes - assign by strongest signal
            signals = {
                'Overconfident Risk Taker': overconfidence / 100,
                'Loss Escalator': loss_aversion / 100,
                'Emotional Reactor': max(recency / 100, impulse / 100),
                'Volatility Sensitive': min(volatility_sens / 5, 1.0),
                'Disciplined': 1 - (overall_bias / 100)
            }
            archetype = max(signals, key=signals.get)
            confidence = signals[archetype]
            return archetype, confidence
    
    # ========================= CLUSTERING-BASED CLASSIFICATION =========================
    
    def classify_clustering(self, df: pd.DataFrame, n_clusters: int = 5) -> pd.DataFrame:
        """
        Classify using K-Means clustering on bias metrics.
        
        Automatically maps clusters to archetypes based on centroids.
        
        Args:
            df: Trade data with bias metrics
            n_clusters: Number of clusters to identify
        
        Returns:
            DataFrame with 'archetype' and 'cluster_id' columns
        """
        df = df.copy()
        
        # Select features for clustering
        features = ['loss_aversion', 'overconfidence_score', 'recency_bias',
                   'anchoring_bias', 'impulse_trading_score']
        
        # Filter available features
        available_features = [f for f in features if f in df.columns]
        
        if len(available_features) < 3:
            # Fall back to rule-based if insufficient features
            return self.classify_rule_based(df)
        
        # Prepare data
        X = df[available_features].fillna(df[available_features].mean()).values
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Cluster
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(X_scaled)
        
        # Map clusters to archetypes
        centroids = kmeans.cluster_centers_
        archetype_map = self._map_clusters_to_archetypes(centroids, available_features)
        
        # Assign archetypes
        df['cluster_id'] = clusters
        df['archetype'] = df['cluster_id'].map(archetype_map)
        
        return df
    
    def _map_clusters_to_archetypes(self, centroids: np.ndarray, features: List[str]) -> Dict:
        """
        Map clusters to archetypes based on centroid characteristics.
        
        Returns: Dict mapping cluster_id -> archetype_name
        """
        archetype_names = [
            'Disciplined',
            'Emotional Reactor',
            'Loss Escalator',
            'Volatility Sensitive',
            'Overconfident Risk Taker'
        ]
        
        cluster_map = {}
        
        for cluster_id, centroid in enumerate(centroids):
            # Unpack centroid (features in order: loss_aversion, overconfidence, recency, anchoring, impulse)
            if len(features) >= 5:
                loss_av, overconf, recency, anchor, impulse = centroid[:5]
            else:
                # Handle fewer features gracefully
                values = dict(zip(features, centroid))
                loss_av = values.get('loss_aversion', 0.5)
                overconf = values.get('overconfidence_score', 0.5)
                recency = values.get('recency_bias', 0.5)
                anchor = values.get('anchoring_bias', 0.5)
                impulse = values.get('impulse_trading_score', 0.5)
            
            # Score each archetype based on centroid
            if overconf > 0.6 and loss_av < 0.4:
                archetype = 'Overconfident Risk Taker'
            elif loss_av > 0.6 and anchor > 0.5:
                archetype = 'Loss Escalator'
            elif recency > 0.7 or impulse > 0.7:
                archetype = 'Emotional Reactor'
            elif loss_av > 0.5 and recency > 0.4:
                archetype = 'Volatility Sensitive'
            else:
                archetype = 'Disciplined'
            
            cluster_map[cluster_id] = archetype
        
        return cluster_map
    
    # ========================= HYBRID CLASSIFICATION =========================
    
    def classify_hybrid(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Combine rule-based and clustering for robust classification.
        
        Uses rule-based as primary, clustering for validation/refinement.
        
        Returns: DataFrame with archetype columns
        """
        # Start with rules
        df = self.classify_rule_based(df)
        
        # Try clustering for additional insights
        try:
            df_clustered = self.classify_clustering(df.copy())
            # Add cluster information
            df['cluster_id'] = df_clustered['cluster_id']
        except:
            pass
        
        return df
    
    # ========================= TRADER-LEVEL PROFILING =========================
    
    def get_trader_profiles(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get trader-level archetype profiles (most frequent archetype per trader).
        
        Args:
            df: Trade data with archetypes assigned
        
        Returns:
            DataFrame with trader_id, primary_archetype, purity, avg_metrics
        """
        if 'archetype' not in df.columns:
            df = self.classify_rule_based(df)
        
        profiles = []
        
        for trader_id in df['trader_id'].unique():
            trader_df = df[df['trader_id'] == trader_id]
            
            # Most common archetype
            primary_archetype = trader_df['archetype'].mode()[0]
            archetype_counts = trader_df['archetype'].value_counts()
            purity = archetype_counts[primary_archetype] / len(trader_df)
            
            # Average metrics
            avg_bias = trader_df['overall_bias_score'].mean() if 'overall_bias_score' in trader_df.columns else None
            avg_pnl = trader_df['pnl'].mean()
            num_trades = len(trader_df)
            
            profiles.append({
                'trader_id': trader_id,
                'primary_archetype': primary_archetype,
                'archetype_purity': purity,
                'avg_overall_bias': avg_bias,
                'avg_pnl': avg_pnl,
                'num_trades': num_trades,
                'pnl_impact': self.ARCHETYPE_PROFILES.get(primary_archetype, {}).get('pnl_impact', 'N/A')
            })
        
        return pd.DataFrame(profiles).sort_values('avg_pnl')
    
    # ========================= ARCHETYPE STATISTICS =========================
    
    def get_archetype_statistics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get aggregate statistics by archetype.
        
        Returns: Summary DataFrame
        """
        if 'archetype' not in df.columns:
            df = self.classify_rule_based(df)
        
        stats_list = []
        
        for archetype in df['archetype'].unique():
            arch_df = df[df['archetype'] == archetype]
            
            stats_list.append({
                'archetype': archetype,
                'num_trades': len(arch_df),
                'num_traders': arch_df['trader_id'].nunique(),
                'avg_pnl': arch_df['pnl'].mean(),
                'median_pnl': arch_df['pnl'].median(),
                'win_rate': (arch_df['pnl'] > 0).sum() / len(arch_df),
                'avg_position_size': arch_df['position_size'].mean(),
                'avg_leverage': arch_df['leverage_ratio'].mean(),
                'avg_loss_streak': arch_df['loss_streak'].mean()
            })
        
        return pd.DataFrame(stats_list).sort_values('avg_pnl', ascending=False)


# Convenience functions
def classify_archetypes(df: pd.DataFrame, strategy: str = 'hybrid') -> pd.DataFrame:
    """
    Classify traders into behavioral archetypes.
    
    Args:
        df: Trade data
        strategy: 'rules', 'clustering', or 'hybrid'
    
    Returns: DataFrame with archetype column
    """
    classifier = ArchetypeClassifier(strategy=strategy)
    
    if strategy == 'rules':
        return classifier.classify_rule_based(df)
    elif strategy == 'clustering':
        return classifier.classify_clustering(df)
    else:  # hybrid
        return classifier.classify_hybrid(df)


def get_archetype_profile(df: pd.DataFrame, trader_id: int = None) -> Dict:
    """
    Get archetype profile for a trader or aggregate.
    
    Returns: Profile dictionary with characteristics and implications
    """
    classifier = ArchetypeClassifier()
    
    if trader_id:
        trader_df = df[df['trader_id'] == trader_id]
        if trader_df.empty:
            return None
        archetype = trader_df['archetype'].mode()[0]
    else:
        archetype = df['archetype'].mode()[0]
    
    return {
        'archetype': archetype,
        'profile': ArchetypeClassifier.ARCHETYPE_PROFILES.get(archetype, {})
    }


if __name__ == "__main__":
    # Example usage
    df = pd.read_csv("engineered_trades.csv")
    
    classifier = ArchetypeClassifier(strategy='hybrid')
    
    print("=" * 80)
    print("BEHAVIORAL ARCHETYPE CLASSIFICATION")
    print("=" * 80)
    
    # Rule-based classification
    df_classified = classifier.classify_rule_based(df)
    
    print("\nArchetype Distribution:")
    print(df_classified['archetype'].value_counts())
    
    print("\nArchetype Statistics:")
    stats = classifier.get_archetype_statistics(df_classified)
    print(stats)
    
    print("\nTrader Profiles:")
    profiles = classifier.get_trader_profiles(df_classified)
    print(profiles.head(10))
    
    print("\nArchetype Detailed Profiles:")
    for arch_name, arch_profile in ArchetypeClassifier.ARCHETYPE_PROFILES.items():
        print(f"\n{arch_name}:")
        print(f"  Description: {arch_profile['description']}")
        print(f"  Expected PnL Impact: {arch_profile['pnl_impact']}")
        print(f"  Key Characteristics:")
        for char in arch_profile['characteristics']:
            print(f"    - {char}")
