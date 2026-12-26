import io, os, tempfile, unittest, uuid, time, base64, zipfile
from cryptography.fernet import Fernet
from app.mfa import code_at, matching_step, encrypt_seed, decrypt_seed, cipher
from pathlib import Path
from fastapi.testclient import TestClient
from openpyxl import Workbook
from app.main import create_app
from app.security import password_hash
from app.db import Database

ORIGIN='http://localhost:8000'
PASSWORD='synthetic-test-only-password!'

class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        url=os.getenv('TEST_DATABASE_URL','sqlite:///'+str(Path(cls.tmp.name)/'test.sqlite'))
        cls.app=create_app(url,ORIGIN,False,font_dir=os.getenv('TEST_FONT_DIR'))
        cls.db=cls.app.state.db
        cls.db.init()
        with cls.db.connection() as c:
            # Only a disposable test database may be used.
            if cls.db.query(c,'SELECT COUNT(*) AS n FROM staff').fetchone()['n']:
                raise RuntimeError('TEST_DATABASE_URL must point to a fresh disposable database')
            for username,role in [('test-admin','admin'),('test-operator','operator')]:
                cls.db.query(c,'INSERT INTO staff(id,username,password_hash,role) VALUES(?,?,?,?)',(str(uuid.uuid4()),username,password_hash(PASSWORD),role))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def login(self,client,username='test-admin'):
        r=client.post('/api/login',json={'username':username,'password':PASSWORD},headers={'Origin':ORIGIN})
        self.assertEqual(r.status_code,200,r.text)
        self.assertIn('HttpOnly',r.headers['set-cookie'])
        return {'Origin':ORIGIN,'X-CSRF-Token':r.json()['csrf']}
    def test_adversarial_requests(self):
        from app.limits import MAX_JSON_BODY, MAX_IMPORT_BODY
        with TestClient(self.app) as c:
            h={'Origin':ORIGIN,'Content-Type':'application/json'}
            r=c.post('/api/login',content=b'x'*(MAX_JSON_BODY+1),headers=h)
            self.assertEqual(r.status_code,413)
            self.assertEqual(r.headers['x-frame-options'],'DENY')
            def chunks():
                yield b'x'*MAX_JSON_BODY
                yield b'x'
            self.assertEqual(c.post('/api/login',content=chunks(),headers=h).status_code,413)
            self.assertEqual(c.post('/api/certificates/import',content=b'x'*(MAX_IMPORT_BODY+1),headers=h).status_code,413)
            h=self.login(c)
            d={'recipient':'Synthetic <b>text</b>','kind':'certificate','issuer':'CI','purpose':'Test','issued_on':'2026-12-21'}
            self.assertEqual(c.post('/api/certificates',json=d,headers={**h,'X-CSRF-Token':b'\xff'}).status_code,403)
            before=len(c.get('/api/certificates').json())
            # Harmless DTD marker: rejects DTD before spreadsheet parsing.
            z=io.BytesIO()
            with zipfile.ZipFile(z,'w') as archive:
                archive.writestr('[Content_Types].xml','<!DOCTYPE test><test/>')
            self.assertEqual(c.post('/api/certificates/import',files={'file':('bad.xlsx',z.getvalue())},headers=h).status_code,422)
            wb=Workbook(); ws=wb.active; ws.append(['recipient','kind','issuer','purpose','issued_on'])
            ws.cell(502,1,'outside limit')
            z=io.BytesIO();wb.save(z)
            self.assertEqual(c.post('/api/certificates/import',files={'file':('oversize.xlsx',z.getvalue())},headers=h).status_code,422)
            csv=b'recipient,kind,issuer,purpose,issued_on\n'+b',,,,\n'*501
            self.assertEqual(c.post('/api/certificates/import',files={'file':('blank.csv',csv)},headers=h).status_code,422)
            self.assertEqual(len(c.get('/api/certificates').json()),before)
            self.assertEqual(c.post('/api/logout',headers=h).status_code,200)
    def test_distributed_login_throttle(self):
        for i in range(9):
            with TestClient(self.app,client=(f'192.0.2.{i+1}',50000)) as c:
                r=c.post('/api/login',json={'username':'cross-ip-test','password':'bad'},headers={'Origin':ORIGIN})
                self.assertEqual(r.status_code,401 if i<8 else 429)
                if i==8:self.assertGreater(int(r.headers['retry-after']),0)
    def test_complete_workflow(self):
        with TestClient(self.app) as c, TestClient(self.app) as anonymous:
            self.assertEqual(c.get('/health').json(),{'status':'ok'})
            self.assertEqual(c.get('/static/caspian-daryn.webp').headers['content-type'],'image/webp')
            self.assertIn('/static/caspian-daryn.webp',c.get('/verify/').text)
            self.assertEqual(anonymous.get('/api/certificates').status_code,401)
            self.assertEqual(anonymous.get('/api/audit').status_code,401)
            self.assertEqual(c.post('/api/login',json={'username':'test-admin','password':PASSWORD}).status_code,403)
            h=self.login(c)
            data={'number':'TEST-0001','recipient':'Сынақ Оқушы','kind':'diploma','issuer':'Caspian Daryn','purpose':'Сынақ олимпиадасы','achievement':'I орын','issued_on':'2026-12-21'}
            self.assertEqual(c.post('/api/certificates',json=data,headers={'Origin':ORIGIN}).status_code,403)
            self.assertEqual(c.post('/api/certificates',json=data,headers={**h,'Origin':'https://evil.example'}).status_code,403)
            r=c.post('/api/certificates',json=data,headers=h);self.assertEqual(r.status_code,201,r.text)
            code=r.json()['code'];path='/api/certificates/'+code
            self.assertEqual(c.post('/api/certificates',json=data,headers=h).status_code,409)
            def lookup(code):return anonymous.post('/api/verify',json={'code':code},headers={'Origin':ORIGIN}).json()
            v=lookup(code);self.assertEqual(v['status'],'valid');self.assertEqual(v['recipient'],'С*** О***')
            self.assertEqual(lookup(str(uuid.uuid4())),{'status':'not_found'})
            self.assertEqual(anonymous.get(path+'/pdf').status_code,401)
            self.assertTrue(c.get(path+'/qr').content.startswith(b'\x89PNG'))
            response=c.get(path+'/pdf');self.assertEqual(response.status_code,200,response.text[:100] if response.status_code!=200 else '')
            self.assertTrue(response.content.startswith(b'%PDF'))
            # Seed only synthetic rate-limit buckets at the current minute to avoid
            # expensive repeated PDF rendering; verify the actual HTTP rejection.
            from unittest.mock import patch
            from app.security import token_hash
            with self.db.connection() as conn:
                staff_id=self.db.query(conn,"SELECT id FROM staff WHERE username=?",('test-admin',)).fetchone()['id']
            now=int(time.time())
            with patch('app.main.time.time',return_value=now):
                for scope,maximum,suffix in [('qr-download',60,'/qr'),('pdf-download',30,'/pdf')]:
                    bucket=token_hash(f'{scope}:all:{staff_id}:{now//60}')
                    with self.db.connection() as conn:
                        self.db.query(conn,'INSERT INTO rate_limits(bucket,hits,expires) VALUES(?,?,?) ON CONFLICT(bucket) DO UPDATE SET hits=excluded.hits,expires=excluded.expires',(bucket,maximum,(now//60+1)*60))
                    limited=c.get(path+suffix)
                    self.assertEqual(limited.status_code,429)
                    self.assertIn('Retry-After',limited.headers)
                    with self.db.connection() as conn:
                        self.db.query(conn,'DELETE FROM rate_limits WHERE bucket=?',(bucket,))
            # Synthetic Excel import (atomic when duplicate).
            wb=Workbook(); ws=wb.active; ws.append(['number','recipient','kind','issuer','purpose','issued_on'])
            ws.append(['TEST-0002','Demo Student','certificate','Demo','Demo event','2026-12-21'])
            b=io.BytesIO();wb.save(b)
            self.assertEqual(c.post('/api/certificates/import',files={'file':('demo.xlsx',b.getvalue())},headers=h).status_code,201)
            csv=b'number,recipient,kind,issuer,purpose,issued_on\nTEST-0003,Demo,certificate,Demo,Demo,2026-12-21\nTEST-0001,Demo,certificate,Demo,Demo,2026-12-21\n'
            self.assertEqual(c.post('/api/certificates/import',files={'file':('demo.csv',csv)},headers=h).status_code,409)
            listed=c.get('/api/certificates').json()
            self.assertEqual(len(listed),2)
            self.assertEqual(set(listed[0]),{'code','number','recipient','revoked'})
            with TestClient(self.app) as operator:
                oh=self.login(operator,'test-operator')
                self.assertEqual(operator.post(path+'/revoke',headers=oh).status_code,403)
                self.assertEqual(operator.get('/api/audit').status_code,403)
            self.assertEqual(c.post(path+'/revoke',headers=h).json(),{'status':'revoked'})
            self.assertEqual(lookup(code),{'status':'revoked'})
            self.assertEqual(c.get(path+'/pdf').status_code,409)
            self.assertIn('revoke',[row['action'] for row in c.get('/api/audit').json()])
            self.assertEqual(c.post('/api/logout',headers=h).status_code,200)
            self.assertEqual(c.get('/api/certificates').status_code,401)
    def test_document_pagination(self):
        with TestClient(self.app) as c:
            self.assertEqual(c.get('/api/certificates/page').status_code,401)
            self.login(c,'test-operator')
            with self.db.connection() as conn:
                actor=self.db.query(conn,'SELECT id FROM staff WHERE username=?',('test-operator',)).fetchone()['id']
                for i in range(205):
                    self.db.query(conn,'INSERT INTO certificates(code,number,recipient,kind,issuer,purpose,achievement,issued_on,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                        (str(uuid.UUID(int=i+300)),f'PAGE-{i:03d}','Synthetic Student','certificate','Synthetic Org','Test','','2026-12-21',actor,2140000000))
            try:
                url='/api/certificates/page'
                for params in ({'size':0},{'size':101},{'cursor':'unknown'},{'cursor':'9223372036854775808.'+str(uuid.UUID(int=1))}):
                    self.assertEqual(c.get(url,params=params).status_code,422)
                found=[]; cursor=None
                for _ in range(8):
                    params={'size':50}
                    if cursor:params['cursor']=cursor
                    result=c.get(url,params=params)
                    self.assertEqual(result.status_code,200,result.text)
                    data=result.json()
                    found.extend(r['number'] for r in data['items'] if r['number'].startswith('PAGE-'))
                    for row in data['items']:self.assertEqual(set(row),{'code','number','recipient','revoked'})
                    cursor=data['next_cursor']
                    if not cursor:break
                self.assertEqual(found,[f'PAGE-{i:03d}' for i in range(205)])
                self.assertIsNone(cursor)
            finally:
                with self.db.connection() as conn:self.db.query(conn,'DELETE FROM certificates WHERE created_at=?',(2140000000,))

    def test_document_search(self):
        endpoint='/api/certificates/search'
        with TestClient(self.app) as c, TestClient(self.app) as anonymous:
            self.assertEqual(anonymous.post(endpoint,json={'q':'SEARCH'}).status_code,401)
            h=self.login(c,'test-operator')
            self.assertEqual(c.post(endpoint,json={'q':'SEARCH'},headers={'Origin':ORIGIN}).status_code,403)
            self.assertEqual(c.post(endpoint,json={'q':'SEARCH','status':'bad'},headers=h).status_code,422)
            self.assertEqual(c.post(endpoint,json={'q':'a'*161},headers=h).status_code,422)
            self.assertEqual(c.post(endpoint,json={'q':'SEARCH','cursor':'bad'},headers=h).status_code,422)
            numbers=['SEARCH-%_01','SEARCH-002','SEARCH-003']
            with self.db.connection() as conn:
                actor=self.db.query(conn,'SELECT id FROM staff WHERE username=?',('test-operator',)).fetchone()['id']
                for i,number in enumerate(numbers):
                    self.db.query(conn,'INSERT INTO certificates(code,number,recipient,kind,issuer,purpose,achievement,issued_on,revoked,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                        (str(uuid.UUID(int=i+900)),number,'Сынақ '+str(i),'certificate','Test','Synthetic','', '2026-12-21',int(i==2),actor,2140000001))
            try:
                def search(**data):
                    r=c.post(endpoint,json=data,headers=h);self.assertEqual(r.status_code,200,r.text);return r.json()
                first=search(q='SEARCH',size=1)
                self.assertEqual(first['items'][0]['number'],numbers[0])
                second=search(q='SEARCH',size=1,cursor=first['next_cursor'])
                self.assertEqual(second['items'][0]['number'],numbers[1])
                third=search(q='SEARCH',size=1,cursor=second['next_cursor'])
                self.assertEqual(third['items'][0]['number'],numbers[2])
                self.assertIsNone(third['next_cursor'])
                self.assertEqual([x['number'] for x in search(q='%_')['items']],[numbers[0]])
                self.assertEqual([x['number'] for x in search(q='Сынақ 1')['items']],[numbers[1]])
                self.assertEqual([x['number'] for x in search(q='SEARCH',status='revoked')['items']],[numbers[2]])
                self.assertEqual(len(search(q='SEARCH',status='valid')['items']),2)
                self.assertEqual(search(q="' OR 1=1 --")['items'],[])
                self.assertEqual(set(first['items'][0]),{'code','number','recipient','revoked'})
            finally:
                with self.db.connection() as conn:self.db.query(conn,'DELETE FROM certificates WHERE created_at=?',(2140000001,))

    def test_mfa_login_and_replay(self):
        key=Fernet.generate_key().decode()
        seed=base64.b32encode(b'12345678901234567890').decode()
        self.assertEqual(code_at(seed,59//30),'287082') # RFC 6238 SHA-1 vector, six digits
        self.assertIsNone(matching_step(seed,'287082',59,last=1))
        self.assertIsNone(decrypt_seed(cipher(Fernet.generate_key().decode()),encrypt_seed(cipher(key),seed)))
        uid=str(uuid.uuid4())
        with self.db.connection() as c:
            self.db.query(c,'INSERT INTO staff(id,username,password_hash,role) VALUES(?,?,?,?)',(uid,'mfa-user',password_hash(PASSWORD),'admin'))
            self.db.query(c,'INSERT INTO staff_mfa VALUES(?,?,?)',(uid,encrypt_seed(cipher(key),seed),-1))
        # The shared integration DB is owned by the fixture user, not the production role.
        # Production MFA and secure cookies are checked against Compose in deployed_flow.
        origin=ORIGIN
        app=create_app(self.db.url,origin,False,mfa_key=key)
        with TestClient(app,base_url=origin) as c:
            data={'username':'mfa-user','password':PASSWORD}
            h={'Origin':origin}
            self.assertEqual(c.post('/api/login',json=data,headers=h).status_code,401)
            self.assertEqual(c.post('/api/login',json={**data,'otp':'abcdef'},headers=h).status_code,401)
            code=code_at(seed,int(time.time())//30)
            r=c.post('/api/login',json={**data,'otp':code},headers=h)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(c.post('/api/login',json={**data,'otp':code},headers=h).status_code,401)
            self.assertEqual(c.get('/api/session').status_code,200)
            with self.db.connection() as conn:
                factor=self.db.query(conn,'SELECT encrypted_seed FROM staff_mfa WHERE staff_id=?',(uid,)).fetchone()
                self.assertNotIn(seed,factor['encrypted_seed'])
    def test_production_fails_closed(self):
        with self.assertRaises(RuntimeError):
            create_app('sqlite:///not-production.sqlite','https://example.org',True)
    def test_public_pages_and_headers(self):
        with TestClient(self.app) as c:
            for path in ['/admin/','/verify/','/static/admin.js','/static/verify.js']:
                r=c.get(path);self.assertEqual(r.status_code,200);self.assertEqual(r.headers['x-frame-options'],'DENY');self.assertEqual(r.headers['cache-control'],'no-store')
            self.assertEqual(c.get('/docs').status_code,404)
            self.assertEqual(c.get('/static/../main.py').status_code,404)
            self.assertEqual(c.post('/api/login',json={'username':'bad','password':'bad'},headers={'Origin':ORIGIN}).status_code,401)
            for _ in range(8): c.post('/api/login',json={'username':'rate-test','password':'bad'},headers={'Origin':ORIGIN})
            self.assertEqual(c.post('/api/login',json={'username':'rate-test','password':'bad'},headers={'Origin':ORIGIN}).status_code,429)

if __name__=='__main__':unittest.main()
