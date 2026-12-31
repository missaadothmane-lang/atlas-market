from urllib.request import Request,urlopen
from urllib.parse import urlencode
import json,subprocess,base64,os
pwd=base64.b64decode(subprocess.check_output(['kubectl','-n','monitoring','get','secret','watch-grafana','-o','jsonpath={.data.admin-password}']))
base='http://127.0.0.1:3001'
def get(path):
    return json.load(urlopen(Request(base+path,headers={'Authorization':'Basic '+base64.b64encode(b'admin:'+pwd).decode()}),timeout=20))
board=get('/api/dashboards/uid/atlas-emsi')['dashboard']
assert len(board['panels'])==6
ds={d['name']:d['uid'] for d in get('/api/datasources')}
print('Grafana:',board['title'],list(ds))
def query(name,path,expr):
    return get('/api/datasources/proxy/uid/'+ds[name]+path+'?'+urlencode({'query':expr}))['data']['result']
rows=query('Prometheus','/api/v1/query','max by(namespace)(up{pod=~"atlas-.*"})')
json.dump(rows,open('preuves/targets.json','w'),indent=2)
print(rows)
assert {r['metric']['namespace'] for r in rows if r['value'][1]=='1'}=={'dev','recette','production'}
logs=query('Loki','/loki/api/v1/query_range','{namespace="recette"}')
assert logs
print('Loki streams:',len(logs))
with open('preuves/grafana.txt','w') as f:
    print(board['title'],*[p['title'] for p in board['panels']], 'Flux Loki en recette',len(logs),sep='\n',file=f)
