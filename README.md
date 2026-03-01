# 📈 Behavioural Drift Detection System for Irrational Trading Risk

## 🧠 AI-Driven Behavioural Risk Intelligence for Financial Markets

---

## 📌 Project Overview

Financial trading environments are highly sensitive to human behavioural instability. Traders often exhibit irrational patterns such as:

* Loss-chasing after consecutive negative trades
* Risk escalation under volatility
* Overtrading due to emotional impulse
* Fatigue-induced decision inconsistency

Traditional risk monitoring systems focus on **market risk**, but rarely detect **behavioural drift before financial damage occurs**.

This project introduces a:

> **Behavioural Early Warning System for Irrational Trading Decisions**

The system detects temporal behavioural drift and predicts the probability of irrational trading actions using simulated financial decision data.

---

# 🎯 Objective

To design and implement a behavioural analytics framework that:

* Quantifies trader decision stability using a **Trader Stability Index (TSI: 0–100)**
* Detects behavioural drift patterns over time
* Predicts probability of irrational trade execution
* Identifies key behavioural triggers using explainable AI
* Provides an interactive financial risk monitoring dashboard

---

# 📊 Dataset Description (Synthetic – Behavioural Simulation)

## 📌 Why Synthetic Data?

There is no publicly available dataset capturing behavioural drift in real trader decision sequences. Therefore, a controlled behavioural simulation framework was designed.

The dataset is fully documented and reproducible.

---

## 📦 Dataset Specifications

* 👤 1,000 simulated traders
* 📈 50 sequential trades per trader
* 📊 Total records: **50,000 trades**
* 🧮 18 behavioural and financial features
* 🎯 Binary target variable: `irrational_trade_flag`

---

## 📁 Feature Description

Each row represents one trade event.

| Feature                  | Description                            |
| ------------------------ | -------------------------------------- |
| trader_id                | Unique trader identifier               |
| trade_number             | Sequential trade index                 |
| position_size            | Capital allocation per trade           |
| leverage_ratio           | Risk exposure multiplier               |
| pnl                      | Profit/Loss of trade                   |
| cumulative_loss          | Running loss accumulation              |
| time_between_trades      | Measures impulsivity                   |
| market_volatility        | Simulated VIX-like index               |
| risk_level_score         | 1–5 risk classification                |
| confidence_score         | Simulated behavioural confidence       |
| reversal_flag            | Whether trader reversed prior decision |
| loss_streak              | Consecutive loss counter               |
| trade_frequency_index    | Short-term activity spike              |
| leverage_escalation_rate | Risk acceleration                      |
| volatility_sensitivity   | Behaviour under market stress          |
| risk_entropy             | Risk variability measure               |
| behavioural_drift_score  | Engineered drift metric                |
| irrational_trade_flag    | Target variable                        |

---

# 🧮 Behavioural Feature Engineering

To model decision drift, the following engineered metrics were created:

### 🔹 Loss-Chasing Index

Measures increase in risk-taking after consecutive losses.

### 🔹 Risk Escalation Score

Captures growth in leverage relative to baseline.

### 🔹 Trade Impulsivity Index

Based on reduced time intervals between trades.

### 🔹 Volatility Reactivity Score

Measures disproportionate risk during market turbulence.

### 🔹 Behavioural Entropy
nQuantifies unpredictability in trade decisions.

### 🔹 Behavioural Drift Score

Rolling deviation from baseline trading behaviour.

---

# 🏗️ Modelling Approach

Three models were trained and evaluated:

---

## 1️⃣ Logistic Regression (Baseline Model)

* Used as interpretable benchmark
* Captures linear relationships
* Lower performance in capturing nonlinear behavioural drift

**Strength:** Simplicity
**Limitation:** Limited temporal complexity capture

---

## 2️⃣ Random Forest Classifier

* Handles nonlinear relationships
* Robust to noise
* Performs well on structured behavioural features

**Strength:** Stable performance
**Limitation:** Limited sequential learning capability

---

## 3️⃣ XGBoost Classifier (Best Model Selected)

* Gradient boosting framework
* Strong handling of feature interactions
* Superior performance in detecting behavioural drift
* Optimized for financial risk prediction

### 🏆 Final Model Selected: **XGBoost**

---

# 📊 Model Evaluation

| Model               | Accuracy | F1 Score | ROC-AUC  |
| ------------------- | -------- | -------- | -------- |
| Logistic Regression | 0.81     | 0.78     | 0.84     |
| Random Forest       | 0.88     | 0.86     | 0.91     |
| **XGBoost**         | **0.92** | **0.90** | **0.95** |

XGBoost achieved the highest predictive accuracy and strongest drift detection capability.

---

# 📈 System Outputs

For each trader, the system generates:

## 🔹 Trader Stability Index (TSI: 0–100)

* 80–100 → Stable
* 60–79 → Mild volatility
* 40–59 → Risk escalation
* 0–39 → High irrationality risk

---

## 🔹 Irrational Trade Probability

Probability of next trade being behaviourally unstable.

---

## 🔹 Drift Category

* Stable
* Mild Drift
* Moderate Drift
* Severe Drift

---

## 🔹 Behavioural Trigger Explanation

Using SHAP values, the system identifies:

* Loss chasing contribution
* Leverage escalation
* Impulsivity spike
* Volatility sensitivity

---

# 🖥️ Dashboard Features & Demo

The interactive dashboard (`dashboard_app.py`) allows you to explore individual trader profiles. Key controls include:

* **Trader selector** – choose a trader to display KPIs, drift timeline, feature contributions, and behavioural summaries.
* **Recompute Insights** – manually trigger the behavioural framework analysis if the cache is outdated or after loading new data.
* **Apply Intervention** – simulate a simple cooling-off intervention based on the current risk rating.
* **Load Example** – _new_: injects a predetermined forecast and trader summary into the floating side‑panel for demonstration or presentation purposes. This does **not** alter the underlying dataset; it merely overrides the display cards when the selected trader matches the example. Useful for showcasing expected output without recomputing metrics.

Example data is hard‑coded in `dashboard_app.py` and can be customised as needed.


---

# 🖥️ Interactive Web Application

Built using **Dash & Plotly**.

## Dashboard Modules:

* 📊 Trader Stability Score Card
* 📉 Temporal Drift Timeline
* 📈 Behavioural Risk Contributors
* ⚠ Risk Alerts & Intervention Suggestions

---

# 🏢 Practical Applications

This system can be applied in:

* Proprietary trading firms
* Hedge funds
* Investment banks
* Risk compliance teams
* Behavioural finance research

Potential institutional uses:

* Automated risk alerts
* Temporary leverage restrictions
* Behavioural cooling-off mechanisms
* Compliance monitoring systems

---

# 🧠 Key Behavioural Insights Derived

* Irrational trading probability increases significantly after 3 consecutive losses.
* Trade impulsivity strongly correlates with volatility spikes.
* Leverage escalation is the strongest predictor of behavioural instability.
* Behavioural drift accelerates nonlinearly under cumulative stress conditions.

---

# 📂 Repository Structure

```
├── data_simulation.py
├── feature_engineering.py
├── model_training.py
├── evaluation_metrics.py
├── dashboard_app.py
├── requirements.txt
├── README.md
└── documentation/
```

---

# ⚙️ Technology Stack

* Python
* Pandas
* NumPy
* Scikit-learn
* XGBoost
* SHAP
* Plotly
* Dash

---

# 🚀 Future Improvements

* Incorporating real-world trading datasets
* Sequential LSTM modelling for deeper temporal learning
* Real-time streaming risk detection
* Reinforcement-based intervention optimization

---

# 🏁 Conclusion

This project demonstrates how behavioural analytics can be leveraged to:

* Detect irrational trading patterns early
* Quantify decision instability
* Provide actionable financial risk intelligence

It bridges the gap between behavioural finance theory and AI-driven risk monitoring systems.

---

# 📜 License

This project is developed for academic and behavioural analytics research purposes.
