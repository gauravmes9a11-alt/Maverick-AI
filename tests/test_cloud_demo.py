"""Offline cloud demo smoke test; no real cloud resources or secrets."""
import json, tempfile, threading, unittest, sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cloud_server as cloud
import app

class CloudTest(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            points={}; created=False
            def fake(url,method='GET',data=None,headers=None,timeout=90):
                nonlocal created
                if url.startswith(app.GEMINI_BASE):
                    self.assertEqual(headers['x-goog-api-key'],'fake-key')
                    if url.endswith(':batchEmbedContents'):
                        return {'embeddings':[{'values':[.01]*app.DIM} for _ in data['requests']]}
                    context=json.loads(data['contents'][0]['parts'][0]['text'])
                    self.assertTrue(context['sources'])
                    return {'candidates':[{'content':{'parts':[{'text':'**ORBIT2026** [S1]'}]}}]}
                self.assertEqual(headers['api-key'],'fake-qkey')
                path=url.removeprefix(cloud.QURL)
                base='/collections/'+cloud.COLLECTION
                if path==base and method=='PUT': created=True; return {'result':True}
                if not created: raise app.Problem('Missing',404)
                if path==base: return {'result':{}}
                if path.endswith('/index?wait=true'): return {'result':True}
                if path.endswith('/points/count'): return {'result':{'count':len(points)}}
                if path.endswith('/points?wait=true'):
                    points.update({p['id']:p for p in data['points']}); return {'result':True}
                if path.endswith('/points/query') or path.endswith('/points/scroll'):
                    self.assertEqual(data['filter'],cloud.FILTER)
                    return {'result':{'points':[dict(p,score=.9) for p in points.values()]}}
                raise AssertionError(path)
            with patch.multiple(cloud,HOST='demo.example.com',PASSCODE='fake-invite-code-123456',QURL='https://test.cloud.qdrant.io:6333',QKEY='fake-qkey',SEEDED=False), patch.multiple(app,DB=Path(tmp)/'demo.sqlite3',KEY='fake-key',KEY_ENV=True,call=fake,q=app.q,coll=app.coll,settings=app.settings):
                cloud.configure()
                server=cloud.BoundedServer(('127.0.0.1',0),cloud.CloudHandler)
                thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
                base=f'http://127.0.0.1:{server.server_port}'
                def request(path,data=None,cookie=None,expect=200,origin='https://demo.example.com',host='demo.example.com'):
                    headers={'Host':host,'Origin':origin,'Content-Type':'application/json','X-Maverick-Request':'1'}
                    if cookie: headers['Cookie']=cookie
                    req=Request(base+path,json.dumps(data).encode() if data is not None else None,headers)
                    try:
                        with urlopen(req) as r: status=r.status; raw=r.read(); response_headers=r.headers
                    except HTTPError as e: status=e.code; raw=e.read(); response_headers=e.headers
                    self.assertEqual(status,expect,raw[:400]); return (json.loads(raw) if path.startswith('/api') or path=='/healthz' else raw),response_headers
                try:
                    request('/healthz',host='health-probe'); request('/',host='wrong.example.com',expect=403)
                    self.assertIn(b'Cloud demo',request('/')[0]); self.assertFalse(request('/api/me')[0]['setup'])
                    request('/api/setup',{},expect=403); request('/api/login',{'name':'demo','password':'wrong'},expect=401)
                    data={'name':'demo','password':cloud.PASSCODE}
                    request('/api/login',data,origin='https://evil.example.com',expect=403)
                    _,h=request('/api/login',data); cookie=h['Set-Cookie'].split(';')[0]; self.assertIn('Secure',h['Set-Cookie']); self.assertIn('HttpOnly',h['Set-Cookie'])
                    _,h2=request('/api/login',data); cookie2=h2['Set-Cookie'].split(';')[0]; self.assertNotEqual(cookie,cookie2)
                    docs=request('/api/documents',cookie=cookie)[0]; self.assertEqual(docs['documents'][0]['chunks'],3)
                    chat=request('/api/chat',{'message':'What is the code?'},cookie)[0]; self.assertIn('ORBIT2026',chat['messages'][-1]['text']); self.assertEqual(len(chat['messages'][-1]['sources']),3)
                    request('/api/chats/'+chat['id'],cookie=cookie2,expect=404); self.assertEqual(request('/api/chats',cookie=cookie2)[0]['chats'],[])
                    for endpoint in ('/api/upload','/api/settings','/api/documents/delete','/api/users','/api/password'): request(endpoint,{},cookie,expect=403)
                    with app.db() as c:
                        uid=c.execute('SELECT user_id FROM sessions WHERE token=?',(app.digest(cookie.split('=',1)[1]),)).fetchone()[0]
                        c.execute('UPDATE demo_limits SET n=12 WHERE bucket=?',('guest:'+uid,))
                    request('/api/chat',{'message':'Limit test'},cookie,expect=429)
                    request('/api/logout',{},cookie); request('/api/chats',cookie=cookie,expect=401)
                finally:
                    server.shutdown(); server.server_close(); thread.join()

if __name__=='__main__': unittest.main()
