"""Dash application for monitoring trader behavioural risk."""

import dash
import dash_bootstrap_components as dbc
from dash import html, dcc
from dash.dependencies import Input, Output, State
import ai_bot
import plotly.express as px
import plotly.graph_objs as go
import pandas as pd
import joblib
import math
import numpy as np
from explainability import per_trader_shap_summary
import behavioural_forecasting as bf
import intervention_analysis as ia
import joblib
import datetime
import os
import requests
import time
import threading
import concurrent.futures
from behavioral_framework import BehavioralAnalysisFramework

# use a polished Bootstrap theme (cyborg for dark, or BOOTSTRAP for light)
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.CYBORG])
# expose the underlying Flask server for WSGI deployments (gunicorn on Render)
server = app.server

# inject a small style block for UI tweaks
app.index_string = app.index_string.replace(
    '</head>',
    '''
    <style>
        /* improve spacing and card appearance */
        .kpi-card { min-width: 120px; padding: 8px; }
        .floating-panel { background: #1a1a1a; border: 1px solid #444; border-radius: 6px; padding: 8px; }
        .navbar-custom { background-color: #091c2e; }
        .control-group .btn { margin-right: 6px; }
        .chart-row { margin-top: 1.5rem; }
        .overview-notes { font-size: 14px; }
    </style>
    </head>''',
)

# Top header component (inserted into layout below)
header_div = html.Div(
    className='top-header',
    children=[
        html.Div([
            html.Span('Behavioural Analytics', className='title')
        ], className='brand'),
        html.Div([
            html.A('Overview', href='#', className='nav-link'),
            html.A('Cohort', href='#', className='nav-link'),
            html.A('AI', href='#', className='nav-link')
        ], className='nav-links'),
        html.Div([
            html.Div([
                html.Div('TSI', className='mini-label'),
                html.Div('--', id='header-tsi', className='mini-value')
            ], className='mini-kpi'),
            html.Div([
                html.Div('Irrational', className='mini-label'),
                html.Div('--', id='header-irrational', className='mini-value')
            ], className='mini-kpi')
        ], className='header-actions')
    ],
    style={'width':'100%'}
)

# placeholder dataset load
try:
    df = pd.read_csv("engineered_trades.csv")
except FileNotFoundError:
    df = pd.DataFrame()

# Initialize behavioral analysis framework
behavioral_framework = BehavioralAnalysisFramework()
behavioral_results = None
behavioral_df = None

# caching: save/load behavioral_results to avoid expensive recompute on dashboard startup
cache_path = os.environ.get('BEHAVIORAL_CACHE_PATH', 'behavioral_cache.joblib')
source_path = 'engineered_trades.csv'
force_recompute = os.environ.get('BEHAVIORAL_FORCE_RECOMPUTE', '0').lower() in ('1', 'true', 'yes')

def _load_behavioral_cache(path):
    try:
        if os.path.exists(path):
            cache = joblib.load(path)
            return cache
    except Exception as e:
        print(f"Warning: failed to load behavioral cache: {e}")
    return None

def _save_behavioral_cache(path, results, src_mtime):
    try:
        joblib.dump({'behavioral_results': results, 'source_mtime': src_mtime, 'created_at': time.time()}, path)
        print(f"Saved behavioral cache to {path}")
    except Exception as e:
        print(f"Warning: failed to save behavioral cache: {e}")

if not df.empty:
    cache = _load_behavioral_cache(cache_path)
    src_mtime = os.path.getmtime(source_path) if os.path.exists(source_path) else 0
    cache_valid = False
    if cache and isinstance(cache, dict):
        cache_src_mtime = cache.get('source_mtime', 0)
        if (not force_recompute) and cache_src_mtime >= src_mtime:
            behavioral_results = cache.get('behavioral_results')
            cache_valid = True

    if cache_valid and behavioral_results is not None:
        try:
            behavioral_df = behavioral_results.get('processed_data')
            print('Loaded behavioral results from cache')
        except Exception:
            behavioral_df = None
    else:
        # Do not run expensive computation at import time if cache missing.
        # Instead, allow manual/background recompute via dashboard button or set BEHAVIORAL_FORCE_RECOMPUTE=1.
        if force_recompute:
            try:
                print('Force recompute requested: computing behavioral framework insights...')
                behavioral_results = behavioral_framework.full_analysis_pipeline(df)
                behavioral_df = behavioral_results.get('processed_data')
                _save_behavioral_cache(cache_path, behavioral_results, src_mtime or time.time())
                print('✓ Behavioral framework ready')
            except Exception as e:
                print(f'Warning: Behavioral framework initialization failed: {e}')
                behavioral_df = None
        else:
            print('No valid behavioral cache found. Set BEHAVIORAL_FORCE_RECOMPUTE=1 or click "Recompute Insights" in the dashboard to generate and cache results.')
            behavioral_df = None

# prepare some placeholder figures
if df.empty:
    tsi_fig = {}
    drift_timeline_fig = {}
    risk_contrib_fig = {}
else:
    tsi_fig = px.histogram(df, x="behavioural_drift_score", title="Drift Score Distribution")
    # sample timeline: mean drift score by trade number
    timeline = df.groupby('trade_number')['behavioural_drift_score'].mean().reset_index()
    drift_timeline_fig = px.line(timeline, x='trade_number', y='behavioural_drift_score',
                                title="Average Drift Over Trades")
    # risk contributors: random example bar chart of features
    risk_contrib_fig = px.bar(
        x=['loss_chasing_index', 'risk_escalation_score', 'impulsivity_index'],
        y=[df['loss_chasing_index'].mean(), df['risk_escalation_score'].mean(), df['impulsivity_index'].mean()],
        title="Mean Behavioural Feature Scores"
    )

# layout with multiple sections using Bootstrap for cleaner UI
# top navigation bar for controls
navbar = dbc.Navbar(
    dbc.Container([
        dbc.NavbarBrand("Trader Behavioural Drift Dashboard", className="text-white"),
        dbc.Nav(
            [
                dbc.NavItem(dbc.Label("Trader", className="text-light me-2")),
                dbc.NavItem(dcc.Dropdown(id='trader-dropdown', options=[{'label': int(t), 'value': int(t)} for t in sorted(df['trader_id'].unique())] if not df.empty else [],
                             value=(int(df['trader_id'].iloc[0]) if not df.empty else None), clearable=False, className='mb-0')),
            ], className='align-items-center'
        ),
        dbc.NavbarToggler(id="navbar-toggler"),
        dbc.Collapse(
            dbc.Nav([
                dbc.Button('Apply Intervention', id='apply-intervention-button', color='danger', className='control-group swirl'),
                dbc.Button('Recompute Insights', id='recompute-button', color='secondary', className='control-group swirl'),
                dbc.NavItem(html.Span(id='intervention-output', className='text-warning ms-3')),
                dbc.NavItem(html.Span(id='recompute-output', className='text-warning ms-3')),
            ], navbar=True, className='ms-auto')
        )
    ]),
    color="dark",
    dark=True,
    className='navbar-custom'
)
app.layout = dbc.Container(fluid=True, style={'backgroundColor': '#0b2545', 'color': '#cfdff6', 'fontFamily': 'Inter, Arial, sans-serif', 'paddingTop': '56px'}, children=[
    navbar,

    # Hero banner (animated)
    dbc.Row(dbc.Col(html.Div([
        html.Div(className='hero-gradient'),
        html.Div([
            html.Div('Cognitive Behavioural Risk Intelligence Engine', className='hero-title'),
            html.Div('Real-time Bias Detection | Drift Forecasting | Intervention Intelligence', className='hero-sub')
        ], style={'position': 'relative', 'zIndex': 2})
    ], className='hero-banner'), width=12), className='mb-4 section-fade'),

    # overview notes row (risk tier, capital at risk, diagnosis) placed above AI panel
    dbc.Row(dbc.Col(html.Div(id='overview-notes', className='text-warning overview-notes'), width=12), className='mb-2'),

    # AI interaction panel (primary action area) placed just below hero banner
    dbc.Row(dbc.Col(html.Div([
        dbc.Button('Generate Insight', id='generate-insight-btn', color='primary'),
        dbc.Input(id='ai-input', placeholder='Ask AI about trader behavior...', className='ai-input', style={'height': '36px'}),
        dbc.Button('Send', id='ai-send-btn', color='secondary', size='sm')
    ], className='ai-panel'), width=12), className='mb-3 section-fade'),

    # AI output panel for insight responses and chat history
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div(id='ai-output', className='mb-3', style={'color': '#EAEAEA'}),
                    html.Div(id='chat-history', style={'maxHeight': '300px', 'overflowY': 'auto', 'padding': '8px', 'backgroundColor': '#0a1f35', 'borderRadius': '4px'}),
                ], style={'padding': '0px'})
            ], color='dark', style={'border': '1px solid #444'})
        ], width=12)
    ], className='mt-3 mb-4'),

    # KPI panel row
    dbc.Row(dbc.Col(id='kpi-panel'), className='my-3 section-fade'),

    # Graphs grid: two columns per row, vertical scroll container
    dbc.Row([
        dbc.Col([
            html.Div(
                className='graphs-container',
                children=html.Div(
                    className='graphs-grid',
                    children=[
                        # Row 1
                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5("Stability Distribution", className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#0d3b66', 'borderBottom': '2px solid #1f7a9f'}),
                                dbc.CardBody(html.Div(dcc.Graph(id="tsi-chart", figure=tsi_fig, config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #1f7a9f'})
                        ]),

                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5('TSI Timeline', className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#123b66', 'borderBottom': '2px solid #1f7a9f'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='drift-timeline', figure=drift_timeline_fig, config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #1f7a9f'})
                        ]),

                        # Row 2
                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5('Risk Contributors', className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#0d663d', 'borderBottom': '2px solid #1f9f5d'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='risk-contrib', figure=risk_contrib_fig, config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #1f9f5d'})
                        ]),

                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5("SHAP Top Contributors", className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#663d0d', 'borderBottom': '2px solid #9f5d1f'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='shap-bar', config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #9f5d1f'})
                        ]),

                        # Row 3
                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5("Cohort Comparison", className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#0d663d', 'borderBottom': '2px solid #1f9f5d'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='cohort-compare', config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #1f9f5d'})
                        ]),

                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5("Behavioural Biases", className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#8b2e3d', 'borderBottom': '2px solid #e74c3c'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='bias-breakdown', config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #e74c3c'})
                        ]),

                        # Row 4
                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5("Behavioral State Timeline", className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#234e52', 'borderBottom': '2px solid #5dade2'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='state-timeline', config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #5dade2'})
                        ]),

                        html.Div(className='graph-card', children=[
                            dbc.Card([
                                dbc.CardHeader(html.H5("Archetype Distribution", className='text-white mb-0 section-header', style={'fontWeight': '700'}), style={'backgroundColor': '#6b4423', 'borderBottom': '2px solid #d4af37'}),
                                dbc.CardBody(html.Div(dcc.Graph(id='archetype-dist', config={'displayModeBar': False}), className='chart-wrapper'))
                            ], color='dark', style={'border': '1px solid #d4af37'})
                        ])
                    ]
                )
            )
        ], width=12)
    ], className='mb-4 section-fade'),

    # Pre-Trade Behavioural Risk Estimator (top of dashboard)
    dbc.Row(dbc.Col(html.Div([
        html.Div([
            html.Div('Pre-Trade Behavioural Risk Estimator', style={'fontWeight':'700','fontSize':'16px','color':'#EAEAEA'}),
        ], style={'flex':'0 0 auto','marginRight':'12px'}),

        html.Div([
            html.Div(className='control', children=[html.Label('Trade size (% of capital)'), dcc.Input(id='pretrade-trade-size', type='number', min=0, max=100, step=1, value=2)]),
        ], style={'flex':'0 0 140px'}),

        html.Div([
            html.Div(className='control', children=[html.Label('Leverage'), dcc.Input(id='pretrade-leverage', type='number', min=1, max=50, step=1, value=1)]),
        ], style={'flex':'0 0 100px'}),

        html.Div([
            html.Div(className='control', children=[html.Label('Stop-loss planned?'), dcc.RadioItems(id='pretrade-stoploss', options=[{'label':'Yes','value':'yes'},{'label':'No','value':'no'}], value='yes', inline=True)]),
        ], style={'flex':'0 0 140px'}),

        html.Div([
            html.Div(className='control', children=[html.Label('Last 3 trades'), dcc.Dropdown(id='pretrade-last3', options=[{'label':s,'value':s} for s in ['WWW','WWL','WLW','WLL','LWW','LWL','LLW','LLL']], value='WLW')]),
        ], style={'flex':'0 0 120px'}),

        html.Div([
            html.Div(className='control', children=[html.Label('Emotional state'), dcc.Slider(id='pretrade-emotion', min=1, max=10, step=1, value=4, tooltip={'placement':'bottom'})]),
            html.Div(className='control', children=[html.Label('Desire to recover losses'), dcc.Slider(id='pretrade-revenge', min=1, max=10, step=1, value=3, tooltip={'placement':'bottom'})])
        ], style={'flex':'1 1 auto','maxWidth':'480px'}),

        html.Div([
            dbc.Button('Evaluate', id='pretrade-evaluate', color='info'),
            dbc.Button('Generate Insight', id='pretrade-generate-insight', color='primary', className='ms-2')
        ], style={'flex':'0 0 auto','marginLeft':'12px'})

    ], className='pretrade-panel'), width=12), className='mb-3 section-fade'),

    # Pretrade KPI row & guidance placeholders
    dbc.Row(dbc.Col(html.Div(id='pretrade-kpi-row'), width=12)),
    dbc.Row(dbc.Col(html.Div(id='pretrade-guidance', className='pretrade-guidance'), width=12)),
    dbc.Row(dbc.Col(html.Div(id='pretrade-whatif', className='pretrade-guidance'), width=12), className='mb-3'),


    # (removed original overview-notes placement; now moved above AI panel)



])

# Floating right-side panel for Forecast + Trader summary (anchored)
floating_panel = html.Div(id='floating-panel', children=[], className='floating-panel', style={
    'position': 'fixed',
    'right': '18px',
    'top': '90px',
    'zIndex': 1050,
    'width': '320px',
    'pointerEvents': 'auto'
})

# store for floating panel override (demo/example)
app.layout.children.append(dcc.Store(id='floating-override-store', data=None))

try:
    app.layout.children.append(floating_panel)
except Exception:
    # fallback: ignore if layout not yet set
    pass

# insert header at the top of the layout if possible
try:
    # place the header before existing layout children for prominent placement
    app.layout.children.insert(0, header_div)
except Exception:
    try:
        app.layout.children.append(header_div)
    except Exception:
        # if layout still not available, ignore silently
        pass

# static layout filled; callbacks to be added for interactivity later

@app.callback(
    Output('kpi-panel', 'children'),
    Output('drift-timeline', 'figure'),
    Output('risk-contrib', 'figure'),
    Output('tsi-chart', 'figure'),
    Output('shap-bar', 'figure'),
    Output('cohort-compare', 'figure'),
    Output('bias-breakdown', 'figure'),
    Output('state-timeline', 'figure'),
    Output('archetype-dist', 'figure'),
    Output('overview-notes', 'children'),
    Output('floating-panel', 'children'),
    Input('trader-dropdown', 'value'),
    Input('floating-override-store', 'data')
)
def update_dashboard(trader_id, override_data):
    if df.empty or trader_id is None:
        return [html.Div()], drift_timeline_fig, risk_contrib_fig, tsi_fig, {}, {}, '', []

    trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number')

    # KPI computations
    rolling_mean = trader_df['rolling_drift_score'].mean()
    # normalize rolling drift score globally
    global_min = df['rolling_drift_score'].min()
    global_max = df['rolling_drift_score'].max()
    norm = 0 if global_max == global_min else (rolling_mean - global_min) / (global_max - global_min)
    tsi = max(0, min(100, 100 - norm * 100))

    last_loss_streak = int(trader_df['loss_streak'].iloc[-1]) if len(trader_df) else 0

    # cumulative pnl
    cum_pnl = trader_df['pnl'].cumsum().iloc[-1] if len(trader_df) else 0.0

    # leverage escalation percentage (last escalation *100)
    last_leverage_escalation = trader_df['leverage_escalation_rate'].iloc[-1] * 100 if 'leverage_escalation_rate' in trader_df.columns and len(trader_df) else 0.0

    # trader percentile ranking (lower rolling_drift_score -> worse)
    trader_mean = rolling_mean
    all_means = df.groupby('trader_id')['rolling_drift_score'].mean()
    percentile = float((all_means < trader_mean).sum() / len(all_means) * 100)

    # load model and scaler if available to compute irrational probability and model confidence
    try:
        model = joblib.load('xgboost_model.pkl')
        scaler = joblib.load('scaler.pkl')
        feature_cols = joblib.load('feature_columns.pkl')
        # prepare last trade features - drop only non-model columns
        feat_df = trader_df.copy()
        # only drop columns that are definitely not features
        non_feature_cols = ['trader_id', 'phase']
        feat_df = feat_df.drop(columns=[col for col in non_feature_cols if col in feat_df.columns])
        # remove irrational_trade_flag and behavioural_state if they exist
        feat_df = feat_df.drop(columns=['irrational_trade_flag', 'behavioural_state'], errors='ignore')
        # DEBUG: print available columns
        print(f"DEBUG: feat_df has columns: {feat_df.columns.tolist()}")
        print(f"DEBUG: feature_cols needs: {feature_cols}")
        missing = [col for col in feature_cols if col not in feat_df.columns]
        if missing:
            print(f"DEBUG: Missing columns: {missing}")
        X_last = feat_df[feature_cols].tail(1)
        X_last_scaled = pd.DataFrame(scaler.transform(X_last), columns=feature_cols)
        prob = float(model.predict_proba(X_last_scaled)[0, 1])
        model_conf = float(np.max(model.predict_proba(X_last_scaled)))
    except Exception as e:
        print(f"DEBUG: Model load error: {str(e)}")
        import traceback
        traceback.print_exc()
        prob = 0.0
        model_conf = 0.0

    # risk category
    if tsi >= 80:
        risk_cat = 'Stable'
        tsi_color = '#0f5132'
    elif tsi >= 60:
        risk_cat = 'Mild Drift'
        tsi_color = '#856404'
    elif tsi >= 40:
        risk_cat = 'Moderate Drift'
        tsi_color = '#b95514'
    else:
        risk_cat = 'Severe Drift'
        tsi_color = '#8b0000'

    # Get behavioral insights if available
    behavioral_insights = {}
    if behavioral_df is not None:
        try:
            trader_behavioral = behavioral_df[behavioral_df['trader_id'] == trader_id]
            if not trader_behavioral.empty:
                latest_behavioral = trader_behavioral.iloc[-1]
                behavioral_insights = {
                    'archetype': latest_behavioral.get('archetype', 'Unknown'),
                    'state': latest_behavioral.get('behavioral_state', 'Unknown'),
                    'overall_bias': latest_behavioral.get('overall_bias_score', 0),
                    'loss_aversion': latest_behavioral.get('loss_aversion', 0),
                    'overconfidence': latest_behavioral.get('overconfidence_score', 0),
                    'impulse_trading': latest_behavioral.get('impulse_trading_score', 0)
                }
        except Exception as e:
            print(f"Error extracting behavioral insights: {e}")

    # attempt to get LSTM forecast and capital-at-risk for display (non-fatal)
    def run_with_timeout(fn, timeout=4):
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(fn)
                return fut.result(timeout=timeout)
        except Exception:
            return None

    try:
        def _compute_lstm():
            preds = bf.predict_next_n(trader_df, n_steps=5, seq_len=20)
            pred_tsi = bf.predicted_tsi_from_drift(preds, df)
            car = bf.capital_at_risk_estimate(trader_df, pred_tsi, n_steps=5)
            return {'pred_drift': preds, 'pred_tsi': pred_tsi, 'car': car}

        forecast_summary = run_with_timeout(_compute_lstm, timeout=4)
    except Exception:
        forecast_summary = None

    # Compact KPI cards and improved layout
    def small_card(title, value, color='dark', subtitle=None, risk_level=None, extra_class=None):
        # card content with typed spans for styling
        lbl = html.Div(title, className='kpi-label')
        val = html.Div(value, className='kpi-value kpi-number')
        body = [lbl, val]
        if subtitle:
            body.append(html.Div(subtitle, className='kpi-sub'))
        card = dbc.Card(
            dbc.CardBody(body),
            color=color, inverse=True,
            className='me-2',
            style={'minWidth': '110px', 'padding': '8px'},
        )
        # risk attribute and additional class
        if risk_level:
            card.dataset = {'risk': risk_level}
        if extra_class:
            card.className = (card.className or '') + ' ' + extra_class
        return card

    # core KPI cards with dynamic risk styling
    def risk_label(val):
        try:
            v = float(val)
        except Exception:
            return 'low'
        if v >= 65:
            return 'high'
        if v >= 50:
            return 'moderate'
        return 'low'

    kpi_cards = [
        small_card('TSI', f"{tsi:.1f}", color='dark', subtitle='Trend Score', risk_level=risk_label(tsi)),
        small_card('Irrational', f"{prob:.2f}", subtitle='Model Prob', risk_level='low'),
        small_card('Model Conf', f"{model_conf:.2f}", risk_level='low'),
        small_card('Cumul. PnL', f"${cum_pnl:,.2f}", risk_level='low'),
        small_card('Lev Esc', f"{last_leverage_escalation:.1f}%", subtitle='Last Escalation', risk_level='moderate'),
        small_card('Percentile', f"{percentile:.1f}", risk_level=risk_label(percentile))
    ]

    # behavioral KPI cards only
    behavioral_kpis = []
    if behavioral_insights:
        archetype = behavioral_insights.get('archetype', 'Unknown')
        state = behavioral_insights.get('state', 'Unknown')
        overall_bias = behavioral_insights.get('overall_bias', 0)

        # color mapping for state
        state_color = 'secondary'
        if state == 'Breakdown':
            state_color = 'danger'
        elif state == 'Bias Dominance':
            state_color = 'warning'
        elif state == 'Escalation':
            state_color = 'warning'
        else:
            state_color = 'success'

        behavioral_kpis = [
            small_card('Archetype', archetype, color='dark', risk_level='premium', extra_class='kpi-card'),
            small_card('State', state, color='dark', risk_level='moderate', extra_class='kpi-card'),
            small_card('Bias Score', f"{overall_bias:.0f}/100", color='dark', risk_level='low', extra_class='kpi-card')
        ]

    # assemble KPI row: left = KPI cards, middle = behavioral kpis
    # apply CSS class to each card for consistent spacing
    for card in kpi_cards:
        card.className = (card.className or '') + ' kpi-card'
    left_col = html.Div(kpi_cards, className='kpi-container', style={'alignItems': 'center'})
    middle_col = html.Div(behavioral_kpis, style={'display': 'flex', 'gap': '8px', 'flexWrap': 'wrap', 'alignItems': 'center'})
    # KPI row: left = KPI cards, middle = behavioral kpis
    kpis = dbc.Row([
        dbc.Col(left_col, width=8),
        dbc.Col(middle_col, width=4)
    ], align='center', className='mb-2')

    # rolling acceleration
    trader_df['rolling_accel'] = trader_df['rolling_drift_score'].diff().fillna(0)

    # update drift timeline for trader (with volatility overlay and accel)
    fig_t = go.Figure()
    fig_t.add_trace(go.Scatter(x=trader_df['trade_number'], y=trader_df['rolling_drift_score'], mode='lines+markers', name='Rolling Drift', line={'color': '#00cc96'}))
    # acceleration as dashed
    fig_t.add_trace(go.Scatter(x=trader_df['trade_number'], y=trader_df['rolling_accel'], mode='lines', name='Rolling Accel', line={'dash': 'dash', 'color': '#ffa600'} , yaxis='y2'))
    # volatility overlay as filled bars on secondary y
    fig_t.add_trace(go.Bar(x=trader_df['trade_number'], y=trader_df['market_volatility'], name='Volatility', marker={'color': 'rgba(29,140,248,0.2)'}, yaxis='y2'))

    # layout with secondary y-axis
    fig_t.update_layout(title=f'TSI Timeline - Trader {trader_id}', yaxis={'title': 'TSI'}, yaxis2={'title': 'Accel / Volatility', 'overlaying': 'y', 'side': 'right', 'showgrid': False}, legend={'orientation': 'h'})

    # add threshold shading
    fig_t.add_hrect(y0=0, y1=40, fillcolor='#8b0000', opacity=0.06, line_width=0)
    fig_t.add_hrect(y0=40, y1=60, fillcolor='#ffd700', opacity=0.04, line_width=0)
    fig_t.add_hrect(y0=60, y1=100, fillcolor='#006400', opacity=0.03, line_width=0)

    # mark drift onset detection point: first point where rolling_drift_score < 40
    onset_idx = trader_df[trader_df['rolling_drift_score'] < 40]
    if not onset_idx.empty:
        onset_trade = int(onset_idx['trade_number'].iloc[0])
        fig_t.add_vline(x=onset_trade, line=dict(color='red', dash='dot'), annotation_text='Drift Onset', annotation_position='top right')

    # forecast next 5 trades using linear trend on rolling_drift_score
    try:
        from sklearn.linear_model import LinearRegression
        x_vals = trader_df['trade_number'].values.reshape(-1, 1)
        y_vals = trader_df['rolling_drift_score'].values
        if len(x_vals) >= 2:
            lr = LinearRegression().fit(x_vals, y_vals)
            future_x = np.arange(x_vals.max() + 1, x_vals.max() + 6).reshape(-1, 1)
            future_y = lr.predict(future_x)
            fig_t.add_trace(go.Scatter(x=future_x.flatten(), y=future_y, mode='lines+markers', name='Forecast', line={'dash': 'dot', 'color': '#636efa'}))
    except Exception:
        pass

    # try adding LSTM forecast overlay if available
    try:
        if forecast_summary is not None:
            last_trade = trader_df['trade_number'].max()
            future_x = np.arange(last_trade + 1, last_trade + 1 + len(forecast_summary['pred_drift']))
            fig_t.add_trace(go.Scatter(x=future_x, y=forecast_summary['pred_drift'], mode='lines+markers', name='LSTM Forecast', line={'dash': 'dash', 'color': '#ff6692'}))
    except Exception:
        pass

    # risk contributors: show top mean feature scores for trader
    contrib_feats = ['loss_chasing_index', 'risk_escalation_score', 'impulsivity_index', 'volatility_sensitivity', 'behavioural_entropy']
    means = [trader_df[c].mean() if c in trader_df.columns else 0 for c in contrib_feats]
    fig_c = px.bar(x=contrib_feats, y=means, title=f'Mean Behavioural Feature Scores - Trader {trader_id}', color=means)

    # SHAP: per-trade waterfall for last trade
    def _compute_shap():
        try:
            model = joblib.load('xgboost_model.pkl')
            scaler = joblib.load('scaler.pkl')
            feature_cols = joblib.load('feature_columns.pkl')
            # keep only columns the model expects (and drop id/phase)
            feat_df = trader_df.copy()
            feat_df = feat_df.drop(columns=['trader_id', 'phase'], errors='ignore')
            feat_df = feat_df.drop(columns=['irrational_trade_flag'], errors='ignore')
            # ensure we do not accidentally remove any features the model uses
            for col in ['rolling_accel']:
                if col in feat_df.columns and col not in feature_cols:
                    feat_df = feat_df.drop(columns=[col])
            # drop any columns not in feature_cols to match training
            keep = [c for c in feat_df.columns if c in feature_cols]
            missing = [c for c in feature_cols if c not in feat_df.columns]
            if missing:
                print(f"DEBUG: SHAP feature mismatch, missing {missing} for trader {trader_id}")
            feat_df = feat_df[keep]
            X_last = feat_df.tail(1)
            if X_last.empty or X_last.shape[1] == 0:
                return None
            X_last_scaled = pd.DataFrame(scaler.transform(X_last), columns=X_last.columns)
            import shap
            try:
                explainer = shap.TreeExplainer(model)
            except Exception:
                explainer = shap.Explainer(model)
            sv = explainer(X_last_scaled)
            vals = sv.values[0]
            feat_names = X_last_scaled.columns.tolist()
            signed = pd.DataFrame({'feature': feat_names, 'shap': vals})
            signed = signed.sort_values('shap', key=abs, ascending=False).head(10)
            measures = ['relative'] * len(signed)
            fig_wf = go.Figure(go.Waterfall(
                name="SHAP",
                orientation="v",
                x=signed['feature'],
                y=signed['shap'],
                measure=measures,
                decreasing={'marker': {'color': '#ef553b'}},
                increasing={'marker': {'color': '#00cc96'}},
                totals={'marker': {'color': '#636efa'}}
            ))
            fig_wf.update_layout(title='SHAP Waterfall (last trade)', showlegend=False)
            return fig_wf
        except Exception as e:
            print(f"DEBUG: SHAP computation error: {e}")
            return None

    shap_water = run_with_timeout(_compute_shap, timeout=3)
    if not shap_water:
        # fallback empty figure with message
        print(f"DEBUG: SHAP computation returned empty ({shap_water}) for trader {trader_id}")
        shap_water = go.Figure()
        shap_water.add_annotation(
            text="No SHAP data available", xref="paper", yref="paper",
            showarrow=False, font=dict(color="#888", size=14)
        )
        shap_water.update_layout(title="SHAP Waterfall (last trade)", xaxis=dict(visible=False), yaxis=dict(visible=False))

    # heatmap: sample first 50 traders x trade_number rolling_drift_score
    try:
        sample_traders = sorted(df['trader_id'].unique())[:50]
        hm = df[df['trader_id'].isin(sample_traders)].pivot(index='trader_id', columns='trade_number', values='rolling_drift_score')
        # align columns
        hm = hm.fillna(hm.mean().mean())
        heatmap_fig = px.imshow(hm.values, x=hm.columns, y=hm.index, aspect='auto', color_continuous_scale='RdYlGn_r', title='Cohort Rolling Drift Heatmap')
    except Exception:
        heatmap_fig = {}

    # distribution remains global but add trader marker
    try:
        tsi_fig_local = px.histogram(df, x='rolling_drift_score', title='Rolling Drift Distribution')
        tsi_fig_local.add_vline(x=rolling_mean, line=dict(color='blue', dash='dash'), annotation_text='Trader avg', annotation_position='top right')
        # cohort comparison: show percentile and mean on same figure
        tsi_fig_local.add_vline(x=all_means.mean(), line=dict(color='orange', dash='dot'), annotation_text='Cohort mean', annotation_position='bottom right')
    except Exception:
        tsi_fig_local = tsi_fig

    # risk tier classification (tier = risk_cat mapped to numeric)
    tier_map = {'Stable':1, 'Mild Drift':2, 'Moderate Drift':3, 'Severe Drift':4}
    tier = tier_map.get(risk_cat, 0)
    # capital at behavioural risk - simple proxy: capital lost in last 5 trades when risk high
    recent_losses = trader_df.tail(5)[trader_df['pnl'] < 0]['pnl'].sum()
    capital_at_risk = -recent_losses if recent_losses < 0 else 0
    diagnosis = []
    if tsi < 40:
        diagnosis.append('Severe irrationality risk')
    elif tsi < 60:
        diagnosis.append('Elevated drift; monitor leverage')
    else:
        diagnosis.append('Behaviour appears within acceptable bounds')
    behaviour_diag = ' '.join(diagnosis)
    # add to notes area including summary block and behavioural diagnosis
    overview_notes_text = (
        f"Risk tier: {tier} ({risk_cat}); percentile {percentile:.1f}%\n"
        f"Capital at behavioural risk: ${capital_at_risk:,.2f}\n"
        f"Behavioural diagnosis: {behaviour_diag}"
    )

    # append LSTM forecast and capital-at-risk estimate if model exists
    try:
        # predict next 5 drift values and convert to TSI
        preds = bf.predict_next_n(trader_df, n_steps=5, seq_len=20)
        pred_tsi = bf.predicted_tsi_from_drift(preds, df)
        car = bf.capital_at_risk_estimate(trader_df, pred_tsi, n_steps=5)
        overview_notes_text += f"\nForecast TSI (next 5): {', '.join([f'{v:.1f}' for v in pred_tsi])}"
        overview_notes_text += f"\nEstimated capital at risk (next 5 trades): ${car:,.2f}"
    except Exception:
        # model missing or prediction failed; ignore
        pass

    # intervention effectiveness summary
    try:
        if os.path.exists('interventions.csv'):
            inter = pd.read_csv('interventions.csv')
            def _compute_interventions():
                return ia.intervention_effectiveness(df, inter, window=10)
            eff = run_with_timeout(_compute_interventions, timeout=3)
            if eff is not None and not eff.empty:
                eff = eff.dropna(subset=['delta'])
                if not eff.empty:
                    avg_delta = eff['delta'].mean()
                    overview_notes_text += f"\nAverage change in rolling drift after interventions: {avg_delta:.2f}"
    except Exception:
        pass

    # build cohort comparison figure: histogram with trader marker
    try:
        cohort_fig = px.histogram(df, x='rolling_drift_score', title='Cohort Rolling Drift')
        cohort_fig.add_vline(x=rolling_mean, line=dict(color='blue', dash='dash'), annotation_text='Trader avg', annotation_position='top right')
        cohort_fig.add_vline(x=all_means.mean(), line=dict(color='orange', dash='dot'), annotation_text='Cohort mean', annotation_position='bottom right')
    except Exception:
        cohort_fig = {}

    # BEHAVIORAL FRAMEWORK CHARTS
    # 1. Bias breakdown chart
    bias_breakdown_fig = {}
    state_timeline_fig = {}
    archetype_dist_fig = {}
    
    if behavioral_df is not None:
        try:
            # Bias breakdown for current trader
            trader_behavioral = behavioral_df[behavioral_df['trader_id'] == trader_id]
            if not trader_behavioral.empty:
                latest = trader_behavioral.iloc[-1]
                bias_data = {
                    'Bias Type': ['Loss Aversion', 'Overconfidence', 'Recency Bias', 'Anchoring', 'Impulse Trading'],
                    'Score': [
                        latest.get('loss_aversion', 0),
                        latest.get('overconfidence_score', 0),
                        latest.get('recency_bias', 0),
                        latest.get('anchoring_bias', 0),
                        latest.get('impulse_trading_score', 0)
                    ]
                }
                bias_df = pd.DataFrame(bias_data)
                bias_breakdown_fig = px.bar(bias_df, x='Bias Type', y='Score', 
                                           title=f'Cognitive Bias Scores - Trader {trader_id}',
                                           color='Score', color_continuous_scale='Reds',
                                           range_color=[0, 100])
                bias_breakdown_fig.update_layout(yaxis=dict(range=[0, 100]))
        except Exception as e:
            print(f"Error creating bias breakdown: {e}")
    
    # 2. Behavioral state timeline
    if behavioral_df is not None:
        try:
            trader_behavioral = behavioral_df[behavioral_df['trader_id'] == trader_id].sort_values('trade_number')
            if not trader_behavioral.empty and 'behavioral_state' in trader_behavioral.columns:
                # Create a numeric encoding for states
                state_map = {'Stable': 1, 'Escalation': 2, 'Bias Dominance': 3, 'Breakdown': 4}
                trader_behavioral['state_numeric'] = trader_behavioral['behavioral_state'].map(state_map)
                
                state_timeline_fig = px.line(trader_behavioral, x='trade_number', y='overall_bias_score',
                                            title=f'Behavioral State - Trader {trader_id}',
                                            color='behavioral_state')
                
                # Add threshold shading
                state_timeline_fig.add_hrect(y0=0, y1=30, fillcolor='green', opacity=0.05, line_width=0)
                state_timeline_fig.add_hrect(y0=30, y1=50, fillcolor='orange', opacity=0.05, line_width=0)
                state_timeline_fig.add_hrect(y0=50, y1=70, fillcolor='red', opacity=0.05, line_width=0)
                state_timeline_fig.add_hrect(y0=70, y1=100, fillcolor='darkred', opacity=0.05, line_width=0)
        except Exception as e:
            print(f"Error creating state timeline: {e}")
    
    # 3. Archetype distribution
    if behavioral_df is not None:
        try:
            archetype_counts = behavioral_df['archetype'].value_counts()
            archetype_dist_fig = px.pie(values=archetype_counts.values, names=archetype_counts.index,
                                       title='Trader Archetype Distribution')
        except Exception as e:
            print(f"Error creating archetype distribution: {e}")

    # build floating panel children (example overrides only)
    floating_children = []

    # handle override data from example loader
    if override_data and isinstance(override_data, dict) and override_data.get('enabled'):
        if override_data.get('trader_id') == trader_id:
            # create cards based on override values instead of computed forecast/summary
            try:
                pred_tsi_str = ', '.join(str(int(v)) for v in override_data.get('pred_tsi', []))
            except Exception:
                pred_tsi_str = 'n/a'
            try:
                car_str = f"${int(override_data.get('car', 0))}"
            except Exception:
                car_str = 'n/a'
            example_summary = dbc.Card(
                dbc.CardBody([
                    html.H6(f"Trader {trader_id}", className='card-title', style={'margin': 0}),
                    html.Div(f"Archetype: {override_data.get('archetype','?')}", style={'fontSize': '13px', 'marginTop': '6px'}),
                    html.Div(f"State: {override_data.get('state','?')} | Bias: {override_data.get('bias',0)}", style={'fontSize': '13px', 'marginTop': '4px'}),
                ]),
                color='dark', inverse=True, style={'minWidth': '260px', 'padding': '8px'}
            )
            floating_children.append(example_summary)
            # return early to avoid adding computed cards
            return kpis, fig_t, fig_c, tsi_fig_local, shap_water, cohort_fig, bias_breakdown_fig, state_timeline_fig, archetype_dist_fig, overview_notes_text, floating_children
    # default behaviour: floating panel is empty unless override is active

    return kpis, fig_t, fig_c, tsi_fig_local, shap_water, cohort_fig, bias_breakdown_fig, state_timeline_fig, archetype_dist_fig, overview_notes_text, floating_children


# ==================== Pretrade estimator logic ====================
def _sigmoid(x):
    return 1 / (1 + math.exp(-x))


@app.callback(
    Output('pretrade-kpi-row', 'children'),
    Output('pretrade-guidance', 'children'),
    Output('pretrade-whatif', 'children'),
    Input('pretrade-evaluate', 'n_clicks'),
    Input('pretrade-generate-insight', 'n_clicks'),
    State('pretrade-trade-size', 'value'),
    State('pretrade-leverage', 'value'),
    State('pretrade-stoploss', 'value'),
    State('pretrade-last3', 'value'),
    State('pretrade-emotion', 'value'),
    State('pretrade-revenge', 'value')
)
def run_pretrade(n_eval, n_insight, trade_size, leverage, stoploss, last3, emotion, revenge):
    # defaults
    trade_size = float(trade_size or 0)
    leverage = float(leverage or 1)
    stoploss_bin = 1 if stoploss == 'yes' else 0
    emotion_norm = max(0.0, min(1.0, (float(emotion or 1) - 1) / 9.0))
    revenge_norm = max(0.0, min(1.0, (float(revenge or 1) - 1) / 9.0))
    # loss streak count from last3 (count trailing L's)
    s = str(last3 or '')
    loss_streak = 0
    for ch in reversed(s):
        if ch == 'L':
            loss_streak += 1
        else:
            break

    # engineered features
    features = {
        'emotional_score': emotion_norm,
        'loss_streak': loss_streak,
        'leverage_ratio': leverage,
        'risk_per_trade': (trade_size/100.0) * leverage,
        'stoploss': stoploss_bin,
        'revenge_intent': revenge_norm
    }

    # scoring model (weighted scoring -> sigmoid)
    # escalation score weights
    w_esc = {
        'emotional_score': 0.45,
        'loss_streak': 0.2,
        'leverage_ratio': 0.15,
        'risk_per_trade': 0.1,
        'revenge_intent': 0.1
    }
    # impulse score weights
    w_imp = {
        'emotional_score': 0.5,
        'loss_streak': 0.15,
        'revenge_intent': 0.25,
        'risk_per_trade': 0.1
    }

    esc_raw = (features['emotional_score'] * w_esc['emotional_score'] * 2.0
               + (features['loss_streak']/3.0) * w_esc['loss_streak'] * 2.0
               + min(features['leverage_ratio']/10.0,1.0) * w_esc['leverage_ratio'] * 2.0
               + min(features['risk_per_trade'],1.0) * w_esc['risk_per_trade'] * 2.0
               + features['revenge_intent'] * w_esc['revenge_intent'] * 2.0)

    imp_raw = (features['emotional_score'] * w_imp['emotional_score'] * 2.0
               + (features['loss_streak']/3.0) * w_imp['loss_streak'] * 2.0
               + features['revenge_intent'] * w_imp['revenge_intent'] * 2.0
               + min(features['risk_per_trade'],1.0) * w_imp['risk_per_trade'] * 2.0)

    esc_prob = _sigmoid((esc_raw - 0.8) * 2.8) * 100.0
    imp_prob = _sigmoid((imp_raw - 0.7) * 3.0) * 100.0

    # estimated capital at risk (assume default capital or 10k)
    default_capital = 10000.0
    car = default_capital * features['risk_per_trade'] * (imp_prob/100.0)

    # risk tier
    def tier_label(p):
        p = float(p)
        if p < 40: return ('Low Risk', 'risk-low')
        if p < 65: return ('Moderate Risk', 'risk-moderate')
        return ('High Risk', 'risk-high')

    tier, tier_class = tier_label(max(esc_prob, imp_prob))

    # Suggested position size adjustment
    suggested_adj = ''
    if tier == 'High Risk':
        suggested_adj = 'Reduce position size by 30–50% and avoid increasing leverage.'
    elif tier == 'Moderate Risk':
        suggested_adj = 'Use strict stop-loss and avoid scaling into positions.'
    else:
        suggested_adj = 'Proceed within plan; maintain discipline.'

    # AI guidance block (base guidance derived from heuristic tier)
    guidance = []
    if tier == 'High Risk':
        guidance.append(html.Div([html.B('High Emotional Risk Detected', style={'marginRight':'8px'}), html.Span('Avoid trading, consider a 30-minute cooling period.')], style={'color':'#FFCCCC'}))
        guidance.append(html.Ul([html.Li('Reduce position size by 30–50%'), html.Li('Avoid increasing leverage'), html.Li('Consider 30-minute cooling period')]))
    elif tier == 'Moderate Risk':
        guidance.append(html.Div([html.B('Moderate Risk'), html.Span('Use strict stop-loss and avoid scaling positions.')], style={'color':'#FFE9C2'}))
    else:
        guidance.append(html.Div([html.B('Low Risk'), html.Span('Discipline looks good; proceed within plan.')], style={'color':'#DFF8E0'}))

    # If the user requested an AI-generated insight, call the existing AI API and include its reply
    try:
        triggered = None
        if hasattr(dash, 'callback_context'):
            ctx = dash.callback_context
            if ctx.triggered:
                triggered = ctx.triggered[0]['prop_id'].split('.')[0]
        else:
            # older dash versions fallback
            ctx = None

        if triggered == 'pretrade-generate-insight' and n_insight:
            # build a concise prompt describing the pretrade inputs and engineered features
            prompt_lines = [
                f"Trade size (% of capital): {trade_size}",
                f"Leverage: {leverage}",
                f"Stop-loss planned: {stoploss}",
                f"Last3 trades: {last3}",
                f"Emotional state (1-10): {emotion}",
                f"Revenge intent (1-10): {revenge}",
                f"Engineered features: {features}",
                f"Escalation probability: {esc_prob:.1f}%, Impulse probability: {imp_prob:.1f}%"
            ]
            prompt = (
                "You are a concise behavioural trading coach. Given the pre-trade inputs and engineered features below, "
                "provide 3 short, actionable micro-interventions the trader should follow before placing the trade. "
                "Keep the advice practical and empathetic.\n\n" + "\n".join(prompt_lines)
            )
            try:
                ai_reply = ai_bot.ask_bot(prompt)
            except Exception as e:
                ai_reply = f"[AI error: {e}]"

            guidance.insert(0, html.Div([html.B('AI Insight'), html.Div(ai_reply)], style={'marginTop':'8px', 'padding':'8px', 'backgroundColor':'#071a2b', 'borderRadius':'6px'}))
    except Exception:
        # non-fatal: if AI call fails, continue with heuristic guidance
        pass

    # KPI cards
    kpis = html.Div([
        dbc.Card(dbc.CardBody([html.Div('Escalation Prob', className='kpi-label'), html.Div(f"{esc_prob:.0f}%", className='kpi-value')]), color='dark', inverse=True, className='kpi-card'),
        dbc.Card(dbc.CardBody([html.Div('Impulse Risk', className='kpi-label'), html.Div(f"{imp_prob:.0f}%", className='kpi-value')]), color='dark', inverse=True, className='kpi-card'),
        dbc.Card(dbc.CardBody([html.Div('Behavioural Tier', className='kpi-label'), html.Div(tier, className=tier_class)]), color='dark', inverse=True, className='kpi-card'),
        dbc.Card(dbc.CardBody([html.Div('Est. CAR', className='kpi-label'), html.Div(f"${car:,.2f}", className='kpi-value')]), color='dark', inverse=True, className='kpi-card')
    ], className='pretrade-kpis')

    # What-if projection for 20 similar trades (simple expected drawdown estimate)
    avg_loss_pct = 0.02  # assume 2% average loss on impulse
    expected_drawdown_pct = 20 * (imp_prob/100.0) * avg_loss_pct * 100.0  # in percent
    expected_cap_erosion = default_capital * expected_drawdown_pct/100.0
    whatif = html.Div([
        html.Div(html.B('What‑If Projection — 20 similar trades'), style={'marginBottom':'8px'}),
        html.Div(f"Expected Drawdown: {expected_drawdown_pct:.2f}%"),
        html.Div(f"Probability of escalation: {esc_prob:.1f}%"),
        html.Div(f"Estimated capital erosion: ${expected_cap_erosion:,.2f}")
    ])

    return kpis, guidance, whatif



@app.callback(
    Output('intervention-output', 'children'),
    Input('apply-intervention-button', 'n_clicks'),
    Input('trader-dropdown', 'value')
)
def apply_intervention(n_clicks, trader_id):
    """Apply a simple intervention based on current risk category and log it."""
    print(f"apply_intervention callback triggered n_clicks={n_clicks}, trader={trader_id}")
    if not n_clicks or trader_id is None:
        return ''

    # compute simple TSI and risk category
    try:
        trader_df = df[df['trader_id'] == trader_id].sort_values('trade_number')
        rolling_mean = trader_df['rolling_drift_score'].mean()
        global_min = df['rolling_drift_score'].min()
        global_max = df['rolling_drift_score'].max()
        norm = 0 if global_max == global_min else (rolling_mean - global_min) / (global_max - global_min)
        tsi = max(0, min(100, 100 - norm * 100))
    except Exception:
        tsi = None

    if tsi is None:
        action = 'No action (insufficient data)'
    else:
        if tsi >= 80:
            action = 'No action (Stable)'
        elif tsi >= 60:
            action = 'Monitor — suggest cooling-off'
        elif tsi >= 40:
            action = 'Cooling-off + temporary leverage reduction'
        else:
            action = 'Immediate leverage reduction + compliance flag'

    # persist intervention
    out_row = {
        'timestamp': datetime.datetime.utcnow().isoformat(),
        'trader_id': trader_id,
        'action': action,
        'tsi': tsi
    }
    out_path = 'interventions.csv'
    write_header = not os.path.exists(out_path)
    import csv
    with open(out_path, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['timestamp', 'trader_id', 'action', 'tsi'])
        if write_header:
            writer.writeheader()
        writer.writerow(out_row)

    return html.Div([html.Span(f"Intervention applied: {action}", style={'color': '#ffd9d9'})])


@app.callback(
    Output('chat-history', 'children'),
    Input('ai-send-btn', 'n_clicks'),
    State('ai-input', 'value'),
    State('chat-history', 'children'),
    State('trader-dropdown', 'value')
)
def send_chat(n_clicks, message, existing_children, trader_id):
    if not n_clicks or not message:
        return existing_children

    # build trader context
    try:
        trader_df = df[df['trader_id'] == trader_id]
        stats = {
            'avg_drift': round(float(trader_df['rolling_drift_score'].mean()), 2) if len(trader_df) else 0.0,
            'last_pnl': round(float(trader_df['pnl'].iloc[-1]) if len(trader_df) else 0.0, 2),
            'cumulative_losses': round(float(trader_df[trader_df['pnl']<0]['pnl'].sum()), 2)
        }
    except Exception:
        stats = None

    answer = ai_bot.ask_bot(message, trader_context=stats)

    # create chat entries (user then bot)
    user_entry = html.Div(message, style={'textAlign': 'right', 'padding': '6px', 'background': '#1f2a44', 'borderRadius': '6px', 'margin': '4px'})
    bot_entry = html.Div(answer, style={'textAlign': 'left', 'padding': '6px', 'background': '#0b3b61', 'borderRadius': '6px', 'margin': '4px'})

    children = [] if not existing_children else existing_children
    children = list(children) + [user_entry, bot_entry]
    return children


@app.callback(
    Output('floating-override-store', 'data'),
    Input('load-example-button', 'n_clicks'),
)
def load_example(n_clicks):
    if not n_clicks:
        return dash.no_update
    # Example override data for Trader 1 (demo). Values chosen to reflect sample KPIs
    return {
        'enabled': True,
        'trader_id': 1,
        # forecast TSI sequence around mid-50s to mimic example trend
        'pred_tsi': [53, 53, 52, 54, 55],
        # approximate capital at risk similar order of magnitude to cumulative pnl sample
        'car': 1224,
        'archetype': 'Momentum Seeker',
        'state': 'Irrational',
        'bias': 0
    }


@app.callback(
    Output('recompute-output', 'children'),
    Input('recompute-button', 'n_clicks')
)
def recompute_insights(n_clicks):
    if not n_clicks:
        return ''

    def _job():
        global behavioral_results, behavioral_df
        try:
            print('Background recompute started')
            res = behavioral_framework.full_analysis_pipeline(df)
            behavioral_results = res
            behavioral_df = res.get('processed_data')
            src_mtime = os.path.getmtime(source_path) if os.path.exists(source_path) else time.time()
            _save_behavioral_cache(cache_path, res, src_mtime)
            print('Background recompute finished and cache saved')
        except Exception as e:
            print('Background recompute failed:', e)

    thread = threading.Thread(target=_job, daemon=True)
    thread.start()
    return html.Span('Recompute started — running in background', style={'color': '#ffd9d9'})


@app.callback(
    Output('ai-output', 'children'),
    Input('generate-insight-btn', 'n_clicks'),
    Input('trader-dropdown', 'value')
)
def generate_insight(n_clicks, trader_id):
    """Generate AI insight based on current dashboard state, ignoring manual text input."""
    if not n_clicks or trader_id is None:
        return ''
    # build contextual prompt from trader data
    try:
        trader_df = df[df['trader_id'] == trader_id]
        avg_drift = trader_df['rolling_drift_score'].mean()
        last_pnl = trader_df['pnl'].iloc[-1] if len(trader_df) else 0
        losses = trader_df[trader_df['pnl']<0]['pnl'].sum()
        prompt = (
            f"You're a risk analyst. Provide an insight for trader {trader_id} given the following stats: "
            f"average rolling drift {avg_drift:.2f}, last PnL {last_pnl:.2f}, cumulative losses {losses:.2f}. "
            "Suggest potential behavioural interventions." 
        )
    except Exception:
        prompt = "Provide a general behavioural trading risk insight."

    # use ai_bot helper to call local LLM (127.0.0.1:1234)
    try:
        # minimal trader context for improved behavioural suggestions
        trader_df = df[df['trader_id'] == trader_id]
        stats = {
            'avg_drift': round(float(trader_df['rolling_drift_score'].mean()), 2) if len(trader_df) else 0.0,
            'last_pnl': round(float(trader_df['pnl'].iloc[-1]) if len(trader_df) else 0.0, 2),
            'cumulative_losses': round(float(trader_df[trader_df['pnl']<0]['pnl'].sum()), 2)
        }
        reply = ai_bot.quick_insight_from_stats(trader_id, stats)
        return reply
    except Exception as e:
        return f"AI insight failed: {e}"

if __name__ == "__main__":
    # Dash v2+ uses app.run instead of run_server
    app.run(debug=True)
