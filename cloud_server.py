"""Invite-only, read-only cloud recruiter demo for MAVERICK V2.
Run independently of app.py's local entrypoint. No n8n or laptop dependency.
"""
import os, re, json, time, uuid, secrets, threading, hmac
from pathlib import Path
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer

# Keep this instance completely separate from the local account database.
os.environ.setdefault('MAV_DATA_DIR', '/tmp/maverick-recruiter-demo' if os.name != 'nt' else str(Path.home() / 'Maverick-Cloud-Demo-Data'))
import app

HOST = os.getenv('MAV_PUBLIC_HOST') or os.getenv('RENDER_EXTERNAL_HOSTNAME', '')
PORT = int(os.getenv('PORT', '10000'))
PASSCODE = os.getenv('MAV_DEMO_PASSCODE', '')
QURL = os.getenv('QDRANT_URL', '').rstrip('/')
QKEY = os.getenv('QDRANT_API_KEY', '')
MODEL = os.getenv('MAV_CHAT_MODEL', 'gemini-3.5-flash-lite')
COLLECTION = 'maverick_recruiter_demo_v1'
DOC_ID = 'f7a5f17d5ec04b23a847a0cd5df257af'
SESSION_SECONDS = 7200
FILTER = {'must': [{'key':'metadata.document_id','match':{'value':DOC_ID}}]}
SAMPLE = [
    'ORBIT Research Lab is a fictional student research group developing a solar-powered environmental monitoring device. It measures temperature and humidity every 15 minutes. The target battery life is 72 hours.',
    'The ORBIT prototype uses a low-power microcontroller, a solar charging circuit, a temperature and humidity sensor, and a rechargeable battery. The team plans to evaluate measurement accuracy and power consumption. These are design goals, not measured results.',
    'The ORBIT project verification code is ORBIT2026. No project budget or commercial launch date has been specified. This is fictional demonstration content, not real research data.'
]
SEED_LOCK = threading.Lock()
SEEDED = False

def configure():
    global HOST
    if not re.fullmatch(r'[a-zA-Z0-9.-]+', HOST) or '.' not in HOST:
        raise SystemExit('Set MAV_PUBLIC_HOST to your HTTPS web service hostname (without https://), or use Render automatic hostname.')
    HOST = HOST.lower()
    u = urlsplit(QURL)
    if u.scheme != 'https' or not (u.hostname or '').endswith('.cloud.qdrant.io') or u.username or u.password or u.path or u.query or u.fragment or u.port not in (None,443,6333):
        raise SystemExit('QDRANT_URL must be the HTTPS endpoint of your Qdrant Cloud cluster.')
    if not 16 <= len(PASSCODE) <= 256 or not QKEY or not app.KEY or not re.fullmatch(r'gemini-[a-zA-Z0-9.-]{1,100}', MODEL):
        raise SystemExit('Set GEMINI_API_KEY, QDRANT_API_KEY, MAV_DEMO_PASSCODE (16+ characters), and a valid MAV_CHAT_MODEL.')
    app.q = cloud_q
    app.coll = lambda u, mode=None: COLLECTION
    app.settings = lambda u: {'mode':'private','chat':'','form':'','model':MODEL}
    app.init()
    with app.db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS demo_limits(bucket TEXT PRIMARY KEY, n INTEGER NOT NULL)')


def cloud_q(path, method='GET', data=None):
    if not path.startswith('/collections/'+COLLECTION) or path[len('/collections/'+COLLECTION):][:1] not in ('','/','?'):
        raise app.Problem('Demo collection only.', 403)
    if path.endswith(('/points/query','/points/scroll')):
        data = dict(data or {}, filter=FILTER)
    return app.call(QURL+path, method, data, {'api-key':QKEY}, timeout=35)


def seed():
    global SEEDED
    with SEED_LOCK:
        if SEEDED: return
        app.ensure(COLLECTION)
        app.q('/collections/'+COLLECTION+'/index?wait=true','PUT',{'field_name':'metadata.document_id','field_schema':'keyword'})
        result = app.q('/collections/'+COLLECTION+'/points/count','POST',{'exact':True,'filter':FILTER})
        if result.get('result',{}).get('count') != len(SAMPLE):
            vectors = app.embeddings(SAMPLE)
            points = [{'id':str(uuid.uuid5(uuid.NAMESPACE_URL, f'maverick-orbit-demo-{i}')),'vector':v,'payload':{'content':t,'metadata':{'source':'ORBIT Research Lab (fictional demo).txt','document_id':DOC_ID}}} for i,(t,v) in enumerate(zip(SAMPLE,vectors))]
            app.q('/collections/'+COLLECTION+'/points?wait=true','PUT',{'points':points})
        SEEDED = True


def limits(items):
    with app.LOCK, app.db() as c:
        for key, maximum in items:
            row = c.execute('SELECT n FROM demo_limits WHERE bucket=?',(key,)).fetchone()
            if row and row['n'] >= maximum: raise app.Problem('Demo usage limit reached. Contact the project owner or try tomorrow.',429)
        for key,_ in items:
            c.execute('INSERT INTO demo_limits VALUES(?,1) ON CONFLICT(bucket) DO UPDATE SET n=n+1',(key,))


class CloudHandler(app.Handler):
    def setup(self):
        super().setup()
        self.connection.settimeout(25)
    def log_message(self,*args):
        pass
    def send_header(self,keyword,value):
        if keyword.lower()=='set-cookie':
            value += '; Secure'
            value = value.replace('Max-Age=604800',f'Max-Age={SESSION_SECONDS}')
        return super().send_header(keyword,value)
    def check(self,post=False):
        if self.headers.get('Host','').lower() not in (HOST,HOST+':443'):
            raise app.Problem('Invalid host.',403)
        if post and (self.headers.get('Origin') != 'https://'+HOST or self.headers.get('X-Maverick-Request')!='1'):
            raise app.Problem('Invalid request origin.',403)
    def body(self):
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[])) != 1:
            raise app.Problem('Invalid request framing.')
        try: size=int(self.headers.get('Content-Length','0'))
        except ValueError: raise app.Problem('Invalid request size.')
        if not 0<size<=32768: raise app.Problem('Demo request too large.',413)
        return super().body()
    def user(self,required=True):
        u=super().user(required)
        if u and (u['admin'] or not u['name'].startswith('guest-')):
            raise app.Problem('Demo account required.',403)
        return u
    def run(self,post):
        path=urlsplit(self.path).path
        if not post and path=='/healthz': return self.out(200,{'ok':True})
        self.check(post)
        if not post:
            if path in ('/','/index.html','/app.js'):
                file,kind=('cloud-app.js','application/javascript; charset=utf-8') if path=='/app.js' else ('cloud-index.html','text/html; charset=utf-8')
                return self.out(200,(app.ROOT/file).read_bytes(),kind=kind)
            if path=='/api/me':
                u=self.user(False)
                return self.out(200,{'setup':False,'user':{'name':u['name'],'admin':False,'settings':app.settings(u),'keyConfigured':bool(app.KEY),'keyFromEnvironment':True} if u else None})
            if path=='/api/documents':
                self.user(); seed()
            elif path not in ('/style.css','/api/chats') and not re.fullmatch(r'/api/chats/[a-f0-9]{32}',path):
                raise app.Problem('Not found.',404)
            return super().run(False)
        if path=='/api/login':
            data=self.body()
            now=int(time.time())
            limits([(f'login:{now//900}',60)])
            password=data.get('password','')
            if data.get('name')!='demo' or not isinstance(password,str) or len(password)>256 or not hmac.compare_digest(password.encode(),PASSCODE.encode()):
                raise app.Problem('Invalid demo credentials.',401)
            # Every login creates a different account, never a shared chat history.
            with app.LOCK,app.db() as c:
                c.execute('DELETE FROM sessions WHERE expires<=?',(now,))
                c.execute("DELETE FROM users WHERE name LIKE 'guest-%' AND id NOT IN (SELECT user_id FROM sessions)")
                c.execute('DELETE FROM demo_limits WHERE bucket LIKE ? AND bucket != ?',('day:%',f'day:{now//86400}'))
                c.execute('DELETE FROM demo_limits WHERE bucket LIKE ? AND bucket != ?',('login:%',f'login:{now//900}'))
                c.execute("DELETE FROM demo_limits WHERE bucket LIKE 'guest:%' AND substr(bucket,7) NOT IN (SELECT id FROM users)")
                name='guest-'+uuid.uuid4().hex[:16]; uid=uuid.uuid4().hex
                # Guest cannot use an account password; only the invite flow signs in.
                c.execute('INSERT INTO users(id,name,password,admin) VALUES(?,?,?,0)',(uid,name,'invite-only'))
                token=secrets.token_urlsafe(32)
                c.execute('INSERT INTO sessions VALUES(?,?,?)',(app.digest(token),uid,now+SESSION_SECONDS))
            return self.out(200,{'ok':True},cookie=token)
        if path not in ('/api/logout','/api/chat','/api/chats/rename','/api/chats/delete'):
            raise app.Problem('This recruiter demo uses read-only fictional documents. Uploads, settings and account changes are disabled.',403)
        u=self.user()
        if path=='/api/chat':
            now=int(time.time()); limits([(f'day:{now//86400}',60),(f'guest:{u["id"]}',12)])
            seed()
        return super().run(True)


class BoundedServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,*args,**kwargs):
        self.slots=threading.BoundedSemaphore(8)
        super().__init__(*args,**kwargs)
    def process_request(self,request,address):
        if not self.slots.acquire(False):
            try: request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
            except OSError: pass
            self.shutdown_request(request); return
        try: super().process_request(request,address)
        except Exception:
            self.slots.release(); raise
    def process_request_thread(self,*args):
        try: super().process_request_thread(*args)
        finally: self.slots.release()

if __name__=='__main__':
    configure()
    print(f'MAVERICK recruiter demo listening on port {PORT}; public host {HOST}',flush=True)
    with BoundedServer(('0.0.0.0',PORT),CloudHandler) as server:
        server.serve_forever()
