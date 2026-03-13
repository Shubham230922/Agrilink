import importlib.util, sys, os
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
app_path = os.path.join(proj_root, 'app.py')
spec = importlib.util.spec_from_file_location('agrilink_app', app_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
app = getattr(mod, 'app')
print('\n'.join(sorted(str(r) for r in app.url_map.iter_rules())))
print('\nENDPOINT NAMES:')
for rule in app.url_map.iter_rules():
    print(rule.endpoint)
