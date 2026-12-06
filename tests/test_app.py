"""Offline integration tests. Fake external services; real HTTP, SQLite, PDF and Markdown."""
import os, sys, tempfile, threading, json, base64, unittest, io, importlib
from pathlib import Path
from urllib.request import Request, build_opener, HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from unittest.mock import patch
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app

def pdf_bytes():
    w=PdfWriter(); p=w.add_blank_page(612,792)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
    s=DecodedStreamObject(); s.set_data(b'BT /F1 18 Tf 72 720 Td (Maverick test code ORBIT2026.) Tj ET'); p[NameObject('/Contents')]=w._add_object(s)
    b=io.BytesIO(); w.write(b); return b.getvalue()
class Fake:
    def __init__(self): self.collections={'rag_documents':{}}; self.legacy_calls=[]
    def q(self,path,method='GET',data=None):
        parts=path.split('?')[0].strip('/').split('/'); c=parts[1]; tail='/'.join(parts[2:]);
        if not tail and method=='PUT': self.collections[c]={}; return {'result':True}
        if c not in self.collections: raise app.Problem('Not found',404)
        pts=self.collections[c]
        if not tail: return {'result':{}}
        if tail=='points' and method=='PUT': pts.update({p['id']:p for p in data['points']}); return {'result':True}
        if tail=='points/scroll': return {'result':{'points':list(pts.values()),'next_page_offset':None}}
        if tail=='points/query': return {'result':{'points':[dict(p,score=.9) for p in list(pts.values())[:data['limit']]]}}
        if tail=='points/delete':
            if 'points' in data:
                for k in data['points']: pts.pop(k,None)
            else:
                did=data['filter']['must'][0]['match']['value']; self.collections[c]={k:p for k,p in pts.items() if p['payload']['metadata'].get('document_id')!=did}
            return {'result':True}
        raise AssertionError((path,method))
    def g(self,path,data):
        if path.endswith(':batchEmbedContents'): return {'embeddings':[{'values':[.01]*app.DIM} for _ in data['requests']]}
        body=json.loads(data['contents'][0]['parts'][0]['text']); sources=body['sources']; text='### Answer\n**ORBIT2026** [S1]' if sources else 'No evidence available.'
        return {'candidates':[{'content':{'parts':[{'text':text}]}}]}
    def legacy(self,url,method='GET',data=None,**kwargs): self.legacy_calls.append(data); return [{'output':'## n8n works\n**Connected**'}]
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=(app.DB,app.PORT,app.KEY,app.KEY_ENV); app.DB=Path(self.tmp.name)/'test.db'; app.KEY='mock-key'; app.KEY_ENV=False; app.init(); self.fake=Fake(); self.patches=[patch.object(app,'q',self.fake.q),patch.object(app,'g',self.fake.g),patch.object(app,'call',self.fake.legacy)]; [p.start() for p in self.patches]
        self.s=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); app.PORT=self.s.server_port; self.base=f'http://127.0.0.1:{app.PORT}'; self.thread=threading.Thread(target=self.s.serve_forever,daemon=True); self.thread.start(); self.owner=build_opener(HTTPCookieProcessor(CookieJar())); self.other=build_opener(HTTPCookieProcessor(CookieJar()));
    def tearDown(self):
        self.s.shutdown(); self.s.server_close(); [p.stop() for p in self.patches]; app.DB,app.PORT,app.KEY,app.KEY_ENV=self.old; self.tmp.cleanup()
    def req(self,path,data=None,client=None,expected=200):
        client=client or self.owner; headers={'X-Maverick-Request':'1','Content-Type':'application/json'}; req=Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
        try:
            with client.open(req) as r: code=r.status; raw=r.read()
        except HTTPError as e: code=e.code; raw=e.read()
        self.assertEqual(code,expected,raw[:300]); return json.loads(raw) if path.startswith('/api') else raw
    def setup_owner(self): self.req('/api/setup',{'name':'owner','password':'longpassword123'})
    def test_private_full_flow(self):
        self.req('/api/chats',expected=401); self.setup_owner(); self.req('/api/setup',{'name':'rogue','password':'longpassword123'},expected=409)
        self.req('/api/upload',{'name':'sample.pdf','base64':base64.b64encode(pdf_bytes()).decode()}); docs=self.req('/api/documents')['documents']; self.assertEqual(docs[0]['pages'],[1]); self.assertEqual(docs[0]['chunks'],1)
        chat=self.req('/api/chat',{'message':'What is the code?'}); self.assertIn('<strong>ORBIT2026</strong>',chat['messages'][-1]['html']); self.assertEqual(chat['messages'][-1]['sources'][0]['name'],'sample.pdf'); self.assertEqual(chat['messages'][-1]['sources'][0]['page'],1)
        cid=chat['id']; self.req('/api/chats/rename',{'id':cid,'title':'Renamed'}); regen=self.req('/api/chat',{'id':cid,'regenerate':True}); self.assertEqual(len(regen['messages']),2); self.assertEqual(regen['title'],'Renamed')
        self.req('/api/users',{'name':'other','password':'anotherpassword123'}); self.req('/api/login',{'name':'other','password':'anotherpassword123'},self.other); self.assertEqual(self.req('/api/documents',client=self.other)['documents'],[]); self.req('/api/chats/'+cid,client=self.other,expected=404); self.req('/api/documents/delete',{'id':docs[0]['id']},self.other,expected=404); self.req('/api/settings',{'mode':'legacy','chat':'http://localhost:5678/webhook/a/chat'},self.other,expected=403)
        self.req('/api/documents/delete',{'id':docs[0]['id']}); self.assertEqual(self.req('/api/documents')['documents'],[]); self.req('/api/chats/delete',{'id':cid}); self.assertEqual(self.req('/api/chats')['chats'],[])
        self.req('/api/logout',{}); self.req('/api/chats',expected=401)
    def test_legacy_and_safety(self):
        self.setup_owner(); self.req('/api/settings',{'mode':'legacy','chat':'http://localhost:5678/webhook/a/chat','form':'http://localhost:5678/form/a','model':'gemini-3.5-flash-lite'}); c=self.req('/api/chat',{'message':'Hello'}); self.assertIn('<h2>n8n works</h2>',c['messages'][-1]['html']); self.assertEqual(self.fake.legacy_calls[0]['chatInput'],'Hello'); self.assertEqual(c['messages'][-1]['sources'],[])
        self.req('/api/upload',{'name':'shared.pdf','base64':base64.b64encode(pdf_bytes()).decode()}); self.assertEqual(len(self.fake.collections['rag_documents']),1)
        self.req('/api/settings',{'mode':'shared','chat':'http://localhost:5678/webhook/a/chat','model':'gemini-3.5-flash-lite'}); a=self.req('/api/chat',{'message':'Code?'}); self.assertEqual(a['messages'][-1]['sources'][0]['name'],'shared.pdf')
        self.req('/api/settings',{'mode':'legacy','chat':'http://evil.com/webhook/a/chat'},expected=400); self.req('/api/upload',{'name':'bad.pdf','base64':'aGVsbG8='},expected=400)
        safe=app.html('<script>alert(1)</script>\n\n[bad](javascript:alert(1))\n\n![x](https://example.com/a.png)'); self.assertNotIn('<script>',safe); self.assertNotIn('<img',safe); self.assertNotIn('href="javascript:',safe); self.assertIn('<table>',app.html('| A | B |\n|---|---|\n| 1 | 2 |'))
        with self.assertRaises(HTTPError) as ctx: self.owner.open(Request(self.base+'/api/logout',data=b'{}',headers={'Content-Type':'application/json'}))
        self.assertEqual(ctx.exception.code,403)
if __name__=='__main__': unittest.main(verbosity=2)
