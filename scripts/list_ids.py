from dashboard_app import app

ids=set()

def walk(comp):
    if isinstance(comp, (list, tuple)):
        for c in comp:
            walk(c)
    elif isinstance(comp, dict):
        for v in comp.values():
            walk(v)
    else:
        try:
            cid = getattr(comp, 'id', None)
            if cid:
                ids.add(cid)
            children = getattr(comp, 'children', None)
            if children is not None:
                walk(children)
        except Exception:
            pass

walk(app.layout)
print('Layout IDs:', sorted(list(ids)))

cbmap = getattr(app, 'callback_map', {})
outs = []
for k,v in cbmap.items():
    for out in v.get('outputs',[]):
        outs.append((out.get('id'), out.get('property')))

print('\nCallback Outputs:')
for o in outs:
    print(o)
