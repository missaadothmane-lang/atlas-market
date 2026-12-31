import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from contextlib import closing
from unittest.mock import patch
import app


class Api(unittest.TestCase):
    def test_checkout(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(app, 'DB', folder+'/test.db'):
            with closing(app.connect()) as db, db:
                app.init(db)
            with app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                cookie=''
                def request(path,body=None,status=200):
                    nonlocal cookie
                    c=HTTPConnection(*server.server_address,timeout=5)
                    c.request('GET' if body is None else 'POST',path,
                              None if body is None else json.dumps(body),
                              {'Content-Type':'application/json','Cookie':cookie})
                    r=c.getresponse()
                    cookie=r.getheader('Set-Cookie',cookie).split(';')[0]
                    self.assertEqual(r.status,status)
                    return r.read()
                try:
                    request('/healthz')
                    request('/readyz')
                    request('/api',status=401)
                    auth=dict(user='admin',password=app.secrets.token_hex(12))
                    request('/setup',auth)
                    request('/setup',auth,403)
                    request('/logout',{})
                    request('/login',auth)
                    request('/supplier',dict(name='Demo'))
                    request('/product',dict(name='Demo',cost=25,price=40,stock=1,minimum=2,category='Test',supplier=1))
                    request('/receive',dict(items={'1':5}))
                    request('/sale',dict(items={'1':-1}),400)
                    cash=dict(user='caisse',password=app.secrets.token_hex(10))
                    request('/password',cash)
                    request('/logout',{})
                    request('/login',cash)
                    request('/receive',dict(items={'1':1}),403)
                    request('/sale',dict(items={'1':1}))
                    result=json.loads(request('/api'))
                    self.assertEqual(len(result['orders']),1)
                    self.assertNotIn('cost',result['products'][0])
                    self.assertIn(b'atlas_seconds_bucket',request('/metrics'))
                    request('/logout',{})
                    for _ in range(5):
                        request('/login',dict(user='admin',password=''),401)
                    request('/login',auth,429)
                finally:
                    server.shutdown()
                    thread.join()
