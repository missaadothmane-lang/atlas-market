import sqlite3, json, os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import closing
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

DB = os.getenv('DB', 'market.db')
def now():
    return datetime.now(ZoneInfo('Africa/Casablanca')).replace(tzinfo=None)

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def init(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY,name TEXT UNIQUE,phone TEXT);
    CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT UNIQUE,category TEXT,
      supplier INTEGER REFERENCES suppliers,cost INTEGER,price INTEGER,stock INTEGER CHECK(stock>=0),minimum INTEGER);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,kind TEXT,stamp TEXT,client TEXT);
    CREATE TABLE IF NOT EXISTS lines(oid INTEGER REFERENCES orders,pid INTEGER REFERENCES products,
      qty INTEGER,unit INTEGER,cost INTEGER,PRIMARY KEY(oid,pid));
    """)
    db.execute('CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,salt BLOB,hash BLOB)')
    if 'operator' not in [r[1] for r in db.execute('PRAGMA table_info(orders)')]:
        db.execute("ALTER TABLE orders ADD COLUMN operator TEXT DEFAULT 'admin'")
    if db.execute('SELECT count(*) FROM suppliers').fetchone()[0]:
        return
    for name in ['Atlas Distribution','Laiterie du Nord','Sources du Rif','Maison Safi']:
        db.execute("INSERT INTO suppliers VALUES(NULL,?,'')",(name,))
    db.executemany('INSERT INTO products VALUES(NULL,?,?,?,?,?,?,?)',[
        ('Huile de table 1 L','Épicerie',1,1450,1800,48,10),
        ('Lait entier 1 L','Frais',2,750,920,14,10),
        ('Eau minérale 1,5 L','Boissons',3,340,500,120,20),
        ('Café moulu 250 g','Épicerie',1,2650,3290,6,8),
        ('Riz long 1 kg','Épicerie',1,1200,1550,32,8),
        ('Jus d’orange 1 L','Boissons',3,1000,1350,27,8),
        ('Savon liquide 500 ml','Hygiène',4,1100,1490,0,6),
        ('Yaourt nature','Frais',2,180,250,64,12),
        ('Thé vert 200 g','Épicerie',1,1750,2200,21,6),
        ('Lessive 2 kg','Hygiène',4,3800,4900,9,10)])
    for i,q in enumerate([9,17,12,20,13,24,6]):
        order(db,'Vente',{'items':{'3':q,'1':q//3,'8':q//2}},now()-timedelta(days=6-i))

def integer(v,low=1):
    if type(v)!=int or not low<=v<=10000000:
        raise ValueError('Quantité ou montant incorrect')
    return v

def field(d,k,default=''):
    s=d.get(k,default)
    if not isinstance(s,str) or not 1<=len(s.strip())<=100:
        raise ValueError('Champ invalide')
    return s.strip()

def order(db,kind,data,date):
    items=data['items']
    if not isinstance(items,dict) or not items:
        raise ValueError('Panier vide')
    oid=db.execute('INSERT INTO orders(kind,stamp,client) VALUES(?,?,?)',
        (kind,date.isoformat(timespec='seconds'),field(data,'client','Comptoir'))).lastrowid
    for pid,q in items.items():
        integer(q)
        p=db.execute('SELECT * FROM products WHERE id=?',(int(pid),)).fetchone()
        if not p or (kind=='Vente' and p['stock']<q):
            raise ValueError('Stock insuffisant ou produit inconnu')
        delta=-q if kind=='Vente' else q
        db.execute('UPDATE products SET stock=stock+? WHERE id=?',(delta,pid))
        unit=p['price'] if kind=='Vente' else p['cost']
        db.execute('INSERT INTO lines VALUES(?,?,?,?,?)',(oid,pid,q,unit,p['cost']))
    return oid

def change(db,path,d):
    db.execute('BEGIN IMMEDIATE')
    if path=='/supplier':
        db.execute('INSERT INTO suppliers VALUES(NULL,?,?)',(field(d,'name'),field(d,'phone','—')))
    elif path=='/product':
        db.execute('INSERT INTO products VALUES(NULL,?,?,?,?,?,?,?)',
           (field(d,'name'),field(d,'category'),integer(d['supplier']),integer(d['cost']),
            integer(d['price']),integer(d['stock'],0),integer(d['minimum'],0)))
    elif path in ('/sale','/receive'):
        return order(db,'Vente' if path=='/sale' else 'Entrée',d,now())
    else:
        raise ValueError('Action inconnue')

def state(db):
    db.execute('BEGIN')
    return dict(today=str(now().date()),**{t:[dict(r) for r in db.execute('SELECT * FROM '+t+' ORDER BY 1 DESC')]
        for t in ('products','suppliers','orders','lines')})

import secrets, hashlib, time, threading
from http.cookies import SimpleCookie, CookieError

sessions={}
attempts={'admin':[], 'caisse':[]}
lock=threading.Lock()

def digest(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)

def password_set(db,user,password):
    if not isinstance(password,str) or not 12<=len(password.strip())<=128:
        raise ValueError('Choisissez entre 12 et 128 caractères.')
    salt=secrets.token_bytes(16)
    db.execute('INSERT OR REPLACE INTO users VALUES(?,?,?)',(user,salt,digest(password,salt)))
    for key,(name,_) in list(sessions.items()):
        if name==user:
            del sessions[key]

def view(db,user):
    result=state(db)
    result['user']=user
    if user=='caisse':
        result['suppliers']=[]
        for p in result['products']:
            p.pop('cost')
        result['orders']=[o for o in result['orders'] if o['operator']==user]
        ids={o['id'] for o in result['orders']}
        result['lines']=[l for l in result['lines'] if l['oid'] in ids]
        for l in result['lines']:
            l.pop('cost')
    return result

class Handler(BaseHTTPRequestHandler):
    def session(self):
        jar=SimpleCookie()
        try:
            jar.load(self.headers.get('Cookie',''))
        except CookieError:
            return '',None
        key=jar['atlas_sid'].value if 'atlas_sid' in jar else ''
        with lock:
            user,end=sessions.get(key,(None,0))
            return key,user if end>time.time() else None

    def login(self,db,data):
        user=data.get('user')
        password=data.get('password')
        if user not in ('admin','caisse') or not isinstance(password,str) or len(password)>128:
            raise ValueError('Identifiants invalides')
        with lock:
            t=time.time()
            attempts[user]=[x for x in attempts[user] if x>t-60]
            if len(attempts[user])>=5:
                return self.reply({'error':'Réessayez dans une minute.'},429)
            if self.path=='/setup':
                if user!='admin' or db.execute('SELECT 1 FROM users').fetchone():
                    return self.reply({'error':'Configuration terminée'},403)
                password_set(db,user,password)
                db.commit()
            else:
                row=db.execute('SELECT * FROM users WHERE name=?',(user,)).fetchone()
                if not row or not secrets.compare_digest(digest(password,row['salt']),row['hash']):
                    attempts[user].append(t)
                    return self.reply({'error':'Identifiants incorrects'},401)
            attempts[user].clear()
            for key,(_,end) in list(sessions.items()):
                if end<=t:
                    del sessions[key]
            key=secrets.token_urlsafe(32)
            sessions[key]=(user,t+28800)
        self.reply({},cookie=key)


    def reply(self,data,status=200,cookie=None):
        html=isinstance(data,bytes)
        body=data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'self'")
        if cookie is not None:
            secure='; Secure' if os.getenv('HTTPS_ONLY')=='1' else ''
            self.send_header('Set-Cookie',f'atlas_sid={cookie}; Path=/; HttpOnly; SameSite=Lax; Max-Age={28800 if cookie else 0}{secure}')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split('?')[0]=='/':
            return self.reply(Path('index.html').read_bytes())
        if self.path=='/api':
            with closing(connect()) as db:
                _,user=self.session()
                if not user:
                    return self.reply({'setup':not bool(db.execute('SELECT 1 FROM users').fetchone())},401)
                return self.reply(view(db,user))
        self.send_error(404)

    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if self.headers.get_content_type()!='application/json' or not 0<n<=65536:
                raise ValueError('Format invalide')
            data=json.loads(self.rfile.read(n))
            if not isinstance(data,dict):
                raise ValueError()
            with closing(connect()) as db, db:
                if self.path in ('/login','/setup'):
                    return self.login(db,data)
                key,user=self.session()
                if self.path=='/logout':
                    with lock:
                        sessions.pop(key,None)
                    return self.reply({},cookie='')
                if not user:
                    return self.reply({'error':'Session expirée'},401)
                if self.path!='/sale' and user!='admin':
                    return self.reply({'error':'Accès réservé au responsable'},403)
                if self.path=='/password':
                    target=data.get('user')
                    if target not in ('admin','caisse'):
                        raise ValueError('Compte invalide')
                    with lock:
                        password_set(db,target,data.get('password'))
                        db.commit()
                    return self.reply({})
                oid=change(db,self.path,data)
                if oid:
                    db.execute('UPDATE orders SET operator=? WHERE id=?',(user,oid))
            self.reply({'id':oid})
        except sqlite3.IntegrityError:
            self.reply({'error':'Doublon ou référence invalide'},400)
        except (TypeError,ValueError,KeyError,OverflowError) as e:
            self.reply({'error':str(e) or 'Données invalides'},400)

if __name__=='__main__':
    with closing(connect()) as db, db:
        init(db)
    ThreadingHTTPServer(('0.0.0.0',8000),Handler).serve_forever()
