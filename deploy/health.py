import json
from urllib.request import urlopen
with urlopen('http://127.0.0.1:8000/health',timeout=5) as r:
    data=json.load(r)
    if data.get('status')!='ok': raise SystemExit(1)
    print(data)
