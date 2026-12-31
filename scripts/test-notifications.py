"""Exercise Alertmanager Slack output using a local receiver only."""
import base64
import json
import sys
import tempfile
import threading
import time
import subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import urlopen, Request
import yaml

received = []


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        received.append(payload)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')


def test():
    names = [r['alert'] for r in yaml.safe_load(Path('monitoring/rules.yml').read_text())['groups'][0]['rules']]
    rendered = subprocess.check_output(['helm', 'template', 'watch', sys.argv[1],
                                        '-n', 'monitoring', '-f', 'monitoring/stack.yaml'])
    raw = next(o['data']['alertmanager.yaml'] for o in yaml.safe_load_all(rendered)
               if o and o.get('kind') == 'Secret' and 'alertmanager.yaml' in o.get('data', {}))
    cfg = yaml.safe_load(base64.b64decode(raw))
    with tempfile.TemporaryDirectory() as d, HTTPServer(('127.0.0.1', 0), Receiver) as receiver:
        threading.Thread(target=receiver.serve_forever, daemon=True).start()
        secret = Path(d)/'url'
        secret.write_text('http://127.0.0.1:%s/slack' % receiver.server_port)
        for target in cfg['receivers']:
            for slack in target.get('slack_configs', []):
                slack['api_url_file'] = str(secret)
        conf = Path(d)/'alertmanager.yaml'
        conf.write_text(yaml.safe_dump(cfg))
        subprocess.run(['amtool','check-config',str(conf)],check=True)
        proc = subprocess.Popen(['alertmanager','--config.file='+str(conf),'--storage.path='+d,
                                 '--web.listen-address=127.0.0.1:19093','--cluster.listen-address='])
        try:
            api = 'http://127.0.0.1:19093'
            for _ in range(50):
                if proc.poll() is not None:
                    raise RuntimeError('Alertmanager stopped')
                try:
                    urlopen(api+'/-/ready', timeout=1).close()
                    break
                except OSError:
                    time.sleep(.1)
            events = [{'labels':dict(alertname=n,namespace='recette')} for n in names]
            t = time.monotonic()
            urlopen(Request(api+'/api/v2/alerts', json.dumps(events).encode(),
                            {'Content-Type':'application/json'}),timeout=5).close()
            while time.monotonic()-t < 35 and len(received)<len(names):
                time.sleep(.2)
            for name in names:
                assert any(name in str(x['attachments']) and x['channel']=='#atlas' for x in received), name
                print(name, 'OK')
            print('Local Slack-compatible receiver, %.1fs' % (time.monotonic()-t))
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            receiver.shutdown()


if __name__ == '__main__':
    test()
