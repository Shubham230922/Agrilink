import importlib.util
import os
import sys

proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
app_path = os.path.join(proj_root, 'app.py')
if not os.path.exists(app_path):
    raise SystemExit(f'app.py not found at {app_path}')

spec = importlib.util.spec_from_file_location('agrilink_app', app_path)
mod = importlib.util.module_from_spec(spec)
sys.modules['agrilink_app'] = mod
spec.loader.exec_module(mod)
app = getattr(mod, 'app', None)
if app is None:
    raise SystemExit('Could not load Flask app from app.py')

OUTPUT = os.path.join(os.path.dirname(__file__), 'farmer_dashboard_rendered.html')
with app.test_client() as c:
    # Ensure logged out first
    c.get('/logout')
    data = {'phone': '9000000000', 'password': 'testpass'}
    resp = c.post('/login', data=data, follow_redirects=True)
    print('POST /login ->', resp.status_code)
    # After following redirects, try to get the farmer dashboard directly
    resp2 = c.get('/farmer_dashboard')
    print('GET /farmer_dashboard ->', resp2.status_code)
    html = resp2.get_data(as_text=True)
    with open(OUTPUT, 'w', encoding='utf-8') as f:
        f.write(html)
    print('Saved rendered dashboard to', OUTPUT)
