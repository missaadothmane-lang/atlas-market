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

# Verify all panel queries through Grafana before keeping a screenshot.
panels={}
for panel in board['panels']:
    values=query('Prometheus','/api/v1/query',panel['targets'][0]['expr'])
    panels[panel['title']]=values
    print(panel['title'],len(values))
with open('preuves/mesures.json','w') as f:
    json.dump(panels,f,indent=2,ensure_ascii=False)
from playwright.sync_api import sync_playwright
import shutil
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"))
    page=browser.new_page(viewport={"width":1560,"height":1150})
    response=page.request.post(base+'/login',data={'user':'admin','password':pwd.decode()})
    assert response.ok
    page.goto(base+'/d/atlas-emsi/atlas?from=now-5m&to=now&kiosk')
    page.get_by_text('Disponibilité',exact=False).first.wait_for(timeout=45000)
    page.wait_for_function('document.querySelectorAll("canvas").length>=4',timeout=45000)
    page.wait_for_timeout(6000)
    page.screenshot(path='preuves/Grafana.png')
    browser.close()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"))
    page=browser.new_page(viewport={"width":1380,"height":700})
    page.goto('http://127.0.0.1:18025/')
    page.get_by_text('Atlas / AtlasLent / test-smtp',exact=False).first.wait_for(timeout=20000)
    page.screenshot(path='preuves/Mailpit.png')
    browser.close()
