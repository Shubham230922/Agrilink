import requests
from http import cookiejar

BASE = 'http://127.0.0.1:5000'
LOGIN = BASE + '/login'
DASH = BASE + '/farmer_dashboard'
OUT = 'scripts/farmer_dashboard_rendered_http.html'

s = requests.Session()
# Post login form
resp = s.post(LOGIN, data={'phone':'9000000000','password':'testpass'})
print('POST /login status', resp.status_code)
# Get dashboard
r = s.get(DASH)
print('GET /farmer_dashboard status', r.status_code)
open(OUT,'w',encoding='utf-8').write(r.text)
print('Saved', OUT)
