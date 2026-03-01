import dashboard_app


def test_load_example_returns_override():
    """Loading the example should populate the override store data structure."""
    override = dashboard_app.load_example(1)
    assert isinstance(override, dict)
    assert override.get('enabled') is True
    assert override.get('trader_id') == 1
    # basic fields
    assert 'pred_tsi' in override
    assert 'car' in override
    assert 'archetype' in override
    assert 'state' in override
    assert 'bias' in override


def test_update_dashboard_applies_override_for_matching_trader():
    """When override data matches the selected trader, the floating panel should use example cards."""
    override = dashboard_app.load_example(1)
    # simulate selecting trader 1 which matches override record
    outputs = dashboard_app.update_dashboard(1, override)
    assert len(outputs) == 11
    floating = outputs[-1]
    assert isinstance(floating, list)
    assert len(floating) == 2
    repr_text = ''.join(str(child) for child in floating)
    assert 'Forecast (example)' in repr_text
    assert 'Trader 1' in repr_text


def test_update_dashboard_ignores_override_for_other_trader():
    """Override data should not show when a different trader is selected."""
    override = dashboard_app.load_example(1)
    # choose a non-matching trader id (e.g., 2)
    outputs = dashboard_app.update_dashboard(2, override)
    floating = outputs[-1]
    repr_text = ''.join(str(child) for child in floating)
    assert 'Forecast (example)' not in repr_text


def test_trader1_uses_computed_insights():
    """Trader 1 should display computed behavioral insights, not hardcoded demo values."""
    outputs = dashboard_app.update_dashboard(1, None)
    kpis, *_ , floating = outputs
    # should NOT contain the hardcoded demo values anymore
    repr_text = ''.join(str(child) for child in floating)
    assert 'Emotional Reactor' not in repr_text
    assert 'Bias Dominance' not in repr_text
    assert '32/100' not in repr_text

