import io, os, tempfile, unittest, uuid, time, base64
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
    def test_complete_workflow(self):
        with TestClient(self.app) as c, TestClient(self.app) as anonymous:
            self.assertEqual(c.get('/health').json(),{'status':'ok'})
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
            # Synthetic Excel import (atomic when duplicate).
            wb=Workbook(); ws=wb.active; ws.append(['number','recipient','kind','issuer','purpose','issued_on'])
            ws.append(['TEST-0002','Demo Student','certificate','Demo','Demo event','2026-12-21'])
            b=io.BytesIO();wb.save(b)
            self.assertEqual(c.post('/api/certificates/import',files={'file':('demo.xlsx',b.getvalue())},headers=h).status_code,201)
            csv=b'number,recipient,kind,issuer,purpose,issued_on\nTEST-0003,Demo,certificate,Demo,Demo,2026-12-21\nTEST-0001,Demo,certificate,Demo,Demo,2026-12-21\n'
            self.assertEqual(c.post('/api/certificates/import',files={'file':('demo.csv',csv)},headers=h).status_code,409)
            self.assertEqual(len(c.get('/api/certificates').json()),2)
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
        origin='https://synthetic.example' if self.db.pg else ORIGIN
        app=create_app(self.db.url,origin,self.db.pg,mfa_key=key)
        with TestClient(app,base_url=origin) as c:
            data={'username':'mfa-user','password':PASSWORD}
            h={'Origin':origin}
            self.assertEqual(c.post('/api/login',json=data,headers=h).status_code,401)
            self.assertEqual(c.post('/api/login',json={**data,'otp':'abcdef'},headers=h).status_code,401)
            if self.db.pg:
                self.assertEqual(c.post('/api/login',json={'username':'test-admin','password':PASSWORD},headers=h).status_code,401)
            code=code_at(seed,int(time.time())//30)
            r=c.post('/api/login',json={**data,'otp':code},headers=h)
            self.assertEqual(r.status_code,200,r.text)
            if self.db.pg:self.assertIn('Secure',r.headers['set-cookie'])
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
