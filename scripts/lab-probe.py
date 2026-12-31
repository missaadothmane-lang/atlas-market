"""Measure HTTPS from the runner through Traefik, including rollout and rollback."""
from pathlib import Path
import json
import subprocess
import time

rows = []
start = time.monotonic()
for i in range(240):
    time.sleep(max(0, start + i * .25 - time.monotonic()))
    p = subprocess.run(['curl','--noproxy','*','--max-time','2','--silent',
                        '--cacert','.private/recette/ca.crt','--resolve','recette.atlas.test:443:127.0.0.1',
                        '--write-out','%{http_code} %{time_total}','--output','/dev/null',
                        'https://recette.atlas.test/readyz'],capture_output=True,text=True)
    status, seconds = p.stdout.split()
    rows.append(dict(t=round(time.monotonic()-start,3),code=status,exit=p.returncode,ms=round(float(seconds)*1000,2)))
good = sum(r['code']=='200' and not r['exit'] for r in rows)
summary = dict(requests=len(rows),success=good,percent=100*good/len(rows),
               p95_ms=sorted(r['ms'] for r in rows)[227],duration_s=rows[-1]['t'])
print('HTTPS recette',summary)
Path('preuves/https.json').write_text(json.dumps(dict(summary=summary,requests=rows),indent=2))
