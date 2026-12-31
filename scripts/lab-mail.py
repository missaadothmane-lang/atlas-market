"""Exercise the lab SMTP route with explicitly labelled synthetic events."""
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

names = ['AtlasIndisponible', 'AtlasLent', 'AtlasErreurs']
events = [dict(labels=dict(alertname=name, namespace='test-smtp', severity='warning'),
               annotations=dict(summary='Simulation EMSI sans impact client')) for name in names]
req = Request('http://127.0.0.1:19093/api/v2/alerts', json.dumps(events).encode(),
              {'Content-Type': 'application/json'})
start = time.monotonic()
with urlopen(req, timeout=10) as response:
    assert response.status == 200
expected = {'Atlas / '+name+' / test-smtp' for name in names}
for _ in range(90):
    with urlopen('http://127.0.0.1:18025/api/v1/messages', timeout=5) as response:
        inbox = json.load(response)['messages']
    messages = [{key:m[key] for key in ['Subject','Created','From','To']}
                for m in inbox if m['Subject'] in expected]
    if {m['Subject'] for m in messages} == expected:
        break
    time.sleep(1)
else:
    raise RuntimeError('Messages absents: '+str(expected-{m['Subject'] for m in messages}))
elapsed = round(time.monotonic()-start, 2)
Path('preuves/mailpit.json').write_text(json.dumps(dict(seconds=elapsed,messages=messages),indent=2))
print('SMTP Alertmanager → Mailpit OK', elapsed, 's')
