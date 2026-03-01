import dash_bootstrap_components as dbc
import dashboard_app
app = dashboard_app.app
print('callbacks count', len(app.callback_map))
for cb,info in app.callback_map.items():
    print(cb, 'inputs', [i['id'] for i in info['inputs']], 'outputs', [o['id'] for o in info.get('outputs',[])])

# collect ids from layout
from dash.development.base_component import Component

def collect_ids(comp):
    ids=[]
    if isinstance(comp, dict):
        if 'id' in comp: ids.append(comp['id'])
        for v in comp.values(): ids+=collect_ids(v)
    elif isinstance(comp,(list,tuple)):
        for c in comp: ids+=collect_ids(c)
    elif hasattr(comp,'id') and comp.id is not None:
        ids.append(comp.id)
        if hasattr(comp,'children'): ids+=collect_ids(comp.children)
    return ids

layout_ids=collect_ids(app.layout)
print('layout ids', set(layout_ids))
missing=[]
for cb,info in app.callback_map.items():
    for inp in info['inputs']:
        if inp['id'] not in layout_ids:
            missing.append(('input', inp['id']))
    for out in info.get('outputs',[]):
        if out['id'] not in layout_ids:
            missing.append(('output', out['id']))
print('missing', missing)
