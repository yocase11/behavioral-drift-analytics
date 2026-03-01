import dashboard_app
# call update_dashboard with no override data to mimic normal behavior
res = dashboard_app.update_dashboard(1, None)
print(type(res))
print('len', len(res))
print('shap fig', res[4])
