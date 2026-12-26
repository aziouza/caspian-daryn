import os, time, secrets, hmac, uuid, io, csv
from pathlib import Path
from datetime import date
from contextlib import asynccontextmanager
from urllib.parse import urlparse
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Response, Depends, File, UploadFile, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator, ConfigDict
from .db import Database
from .security import password_hash, password_ok, token_hash, valid_username
from .mfa import cipher, decrypt_seed, matching_step
from .documents import qr_image, pdf_document
from .limits import BoundedBodyMiddleware, MAX_UPLOAD
from .imports import validate_xlsx, MAX_ROWS, MAX_COLUMNS
from .migrate import verify_runtime

STATIC=Path(__file__).parent/'static'
FIELDS=('number','recipient','kind','issuer','purpose','achievement','issued_on','disclose_name')
class Login(BaseModel):
    username: str=Field(max_length=64)
    password: str=Field(max_length=256)
    otp: str=Field(default='',max_length=6)
class Certificate(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    number: str=Field(default='',max_length=80)
    recipient: str=Field(min_length=1,max_length=160)
    kind: str
    issuer: str=Field(min_length=1,max_length=160)
    purpose: str=Field(min_length=1,max_length=300)
    achievement: str=Field(default='',max_length=160)
    issued_on: date
    disclose_name: bool=False
    @field_validator('kind')
    @classmethod
    def kind_allowed(cls,v):
        if v not in ('diploma','certificate'): raise ValueError('Invalid kind')
        return v
    @field_validator('number','recipient','issuer','purpose','achievement')
    @classmethod
    def no_control(cls,v):
        if any(ord(c)<32 or ord(c)==127 for c in v): raise ValueError('Control characters are forbidden')
        return v
class Lookup(BaseModel):
    code: uuid.UUID

class DocumentSearch(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    q: str=Field(default='',max_length=160)
    status: Literal['all','valid','revoked']='all'
    cursor: str | None=Field(default=None,max_length=60)
    size: int=Field(default=50,ge=1,le=100)
    @field_validator('q')
    @classmethod
    def no_control(cls,v):
        if any(ord(c)<32 or ord(c)==127 for c in v):raise ValueError('Control characters are forbidden')
        return v

def create_app(database_url=None, origin=None, production=None, font_dir=None, mfa_key=None):
    production=os.getenv('APP_ENV','development')=='production' if production is None else production
    database_url=database_url or os.getenv('DATABASE_URL','sqlite:///./private-data/caspian.db')
    origin=(origin or os.getenv('APP_ORIGIN','http://localhost:8000')).rstrip('/')
    parsed=urlparse(origin)
    if parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.password or not parsed.hostname:
        raise RuntimeError('APP_ORIGIN must be an exact origin')
    if production and (parsed.scheme!='https' or not database_url.startswith(('postgresql://','postgres://'))):
        raise RuntimeError('Production requires HTTPS origin and PostgreSQL')
    if not production and (parsed.hostname not in ('localhost','127.0.0.1','::1') or parsed.scheme!='http'):
        raise RuntimeError('Development origin must be localhost HTTP')
    key=mfa_key if mfa_key is not None else os.getenv('MFA_ENCRYPTION_KEY','')
    if production and not key:raise RuntimeError('Production requires MFA_ENCRYPTION_KEY')
    box=cipher(key) if key else None
    font_dir=Path(font_dir or os.getenv('FONT_DIR',str(Path(__file__).resolve().parents[2]/'assets/fonts')))
    db=Database(database_url)
    cookie='__Host-cd_session' if production else 'cd_session'
    dummy=password_hash(secrets.token_hex(24))
    @asynccontextmanager
    async def lifespan(app):
        if production:
            verify_runtime(db)
        else:
            db.init()
        yield
    app=FastAPI(title='Caspian Daryn',docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.add_middleware(BoundedBodyMiddleware)
    app.state.db=db
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        return JSONResponse(status_code=422,content={"detail":"Invalid request fields"})
    def query(c,s,p=()):return db.query(c,s,p)
    def audit(c,who,action,target):
        query(c,'INSERT INTO audit_log VALUES (?,?,?,?,?)',(str(uuid.uuid4()),who,action,target,int(time.time())))
    def require_origin(request):
        if request.headers.get('origin')!=origin: raise HTTPException(403,'Invalid origin')
    @app.middleware('http')
    async def security_headers(request,call_next):
        response=await call_next(request)
        for k,v in {
            'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
            'Referrer-Policy':'no-referrer','Permissions-Policy':'camera=(), microphone=(), geolocation=()',
            'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        }.items():response.headers[k]=v
        if production:response.headers['Strict-Transport-Security']='max-age=31536000'
        return response
    def limit(request,scope,max_hits,seconds,subject='',per_ip=True):
        now=int(time.time()); window=now//seconds
        ip=(request.client.host if request.client else 'unknown') if per_ip else 'all'
        key=token_hash(f'{scope}:{ip}:{subject}:{window}')
        with db.connection() as c:
            query(c,'DELETE FROM rate_limits WHERE expires<?',(now,))
            hits=query(c,'INSERT INTO rate_limits(bucket,hits,expires) VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET hits=rate_limits.hits+1 RETURNING hits',(key,(window+1)*seconds)).fetchone()['hits']
        if hits>max_hits:raise HTTPException(429,'Too many requests',headers={'Retry-After':str(max(1,(window+1)*seconds-now))})
    def session(request:Request):
        token=request.cookies.get(cookie,'')
        if not token or len(token)>128:raise HTTPException(401,'Authentication required')
        with db.connection() as c:
            sql='SELECT s.token_hash,s.csrf,u.id,u.username,u.role FROM sessions s JOIN staff u ON s.staff_id=u.id WHERE s.token_hash=? AND s.expires>? AND u.active=1'
            if production:sql+=' AND EXISTS (SELECT 1 FROM staff_mfa m WHERE m.staff_id=u.id)'
            row=query(c,sql,(token_hash(token),int(time.time()))).fetchone()
        if not row:raise HTTPException(401,'Authentication required')
        return dict(row)
    def write_session(request:Request,actor=Depends(session)):
        require_origin(request)
        if not hmac.compare_digest(request.headers.get('x-csrf-token','').encode('utf-8'),actor['csrf'].encode('ascii')):raise HTTPException(403,'Invalid CSRF token')
        return actor
    def find(c,code):
        row=query(c,'SELECT * FROM certificates WHERE code=?',(str(code),)).fetchone()
        if not row:raise HTTPException(404,'Document not found')
        return dict(row)
    def new_doc(c,value,actor):
        code=str(uuid.uuid4())
        number=value.number or 'CD-'+str(value.issued_on.year)+'-'+uuid.uuid4().hex.upper()
        query(c,'INSERT INTO certificates(code,number,recipient,kind,issuer,purpose,achievement,issued_on,disclose_name,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(code,number,value.recipient,value.kind,value.issuer,value.purpose,value.achievement,value.issued_on.isoformat(),int(value.disclose_name),actor['id'],int(time.time())))
        audit(c,actor['id'],'issue',code)
        return {'code':code,'number':number}
    def issue_many(values,actor):
        try:
            with db.connection() as c:return [new_doc(c,value,actor) for value in values]
        except Exception as e:
            if isinstance(e, __import__('sqlite3').IntegrityError) or getattr(e,'sqlstate',None)=='23505':
                raise HTTPException(409,'Duplicate document number; nothing saved')
            raise
    def link(code):return origin+'/verify/#code='+str(code)
    @app.get('/health')
    def health():
        with db.connection() as c:query(c,'SELECT 1').fetchone()
        return {'status':'ok'}
    @app.get('/admin/')
    def admin():return FileResponse(STATIC/'admin.html')
    @app.get('/verify/')
    def verifier():return FileResponse(STATIC/'verify.html')
    @app.get('/static/{name}')
    def static(name:str):
        if name=='caspian-daryn.webp':
            logo=STATIC/name
            if not logo.is_file():logo=Path(__file__).resolve().parents[2]/'assets'/name
            if not logo.is_file():raise HTTPException(404)
            return FileResponse(logo,media_type='image/webp')
        if name not in ('admin.js','verify.js','style.css'):raise HTTPException(404)
        return FileResponse(STATIC/name)
    @app.post('/api/login')
    def login(data:Login,request:Request,response:Response):
        require_origin(request)
        limit(request,'login-ip',30,900)
        limit(request,'login-name',8,900,data.username.strip().lower(),per_ip=False)
        with db.connection() as c:
            user=query(c,'SELECT * FROM staff WHERE username=? AND active=1',(data.username.strip().lower(),)).fetchone()
        ok=password_ok(data.password,user['password_hash'] if user else dummy)
        if not user or not ok:raise HTTPException(401,'Invalid credentials')
        token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32); now=int(time.time())
        with db.connection() as c:
            factor=query(c,'SELECT * FROM staff_mfa WHERE staff_id=?',(user['id'],)).fetchone()
            if factor:
                seed=decrypt_seed(box,factor['encrypted_seed']) if box else None
                step=matching_step(seed,data.otp,now,factor['last_step']) if seed else None
                if step is None:raise HTTPException(401,'Invalid credentials')
                changed=query(c,'UPDATE staff_mfa SET last_step=? WHERE staff_id=? AND last_step<? AND encrypted_seed=?',(step,user['id'],step,factor['encrypted_seed']))
                if changed.rowcount!=1:raise HTTPException(401,'Invalid credentials')
            elif production:
                raise HTTPException(401,'Invalid credentials')
            query(c,'DELETE FROM sessions WHERE expires<?',(now,))
            old=request.cookies.get(cookie)
            if old and len(old)<=128:query(c,'DELETE FROM sessions WHERE token_hash=?',(token_hash(old),))
            query(c,'INSERT INTO sessions VALUES(?,?,?,?)',(token_hash(token),user['id'],csrf,now+8*3600))
            audit(c,user['id'],'login','session')
        response.set_cookie(cookie,token,secure=production,httponly=True,samesite='strict',path='/',max_age=8*3600)
        return {'username':user['username'],'role':user['role'],'csrf':csrf}
    @app.get('/api/session')
    def me(actor=Depends(session)):
        return {k:actor[k] for k in ('username','role','csrf')}
    @app.post('/api/logout')
    def logout(response:Response,actor=Depends(write_session)):
        with db.connection() as c:
            query(c,'DELETE FROM sessions WHERE token_hash=?',(actor['token_hash'],));audit(c,actor['id'],'logout','session')
        response.delete_cookie(cookie,path='/',secure=production,httponly=True,samesite='strict')
        return {'ok':True}
    @app.get('/api/certificates')
    def list_docs(actor=Depends(session)):
        with db.connection() as c:
            rows=query(c,'SELECT code,number,recipient,revoked FROM certificates ORDER BY created_at DESC,code LIMIT 200').fetchall()
        return [dict(r) for r in rows]
    def document_page(cursor,size,q='',status='all'):
        sql='SELECT code,number,recipient,revoked,created_at FROM certificates'
        filters=[];params=[]
        if q:
            # Escape SQL LIKE metacharacters; use bound values, not SQL interpolation.
            pattern='%'+q.replace('!','!!').replace('%','!%').replace('_','!_')+'%'
            filters.append("(LOWER(number) LIKE LOWER(?) ESCAPE '!' OR LOWER(recipient) LIKE LOWER(?) ESCAPE '!')")
            params.extend((pattern,pattern))
        if status!='all':
            filters.append('revoked=?')
            params.append(int(status=='revoked'))
        if cursor is not None:
            try:
                timestamp,code=cursor.split('.',1)
                ts=int(timestamp)
                if ts<0 or ts>9223372036854775807 or str(ts)!=timestamp:
                    raise ValueError('Invalid timestamp')
                code=str(uuid.UUID(code))
            except (ValueError, AttributeError):
                raise HTTPException(422,'Invalid page cursor')
            filters.append('(created_at < ? OR (created_at = ? AND code > ?))')
            params.extend((ts,ts,code))
        if filters:sql+=' WHERE '+' AND '.join(filters)
        with db.connection() as c:
            rows=query(c,sql+' ORDER BY created_at DESC,code LIMIT ?',(*params,size+1)).fetchall()
        more=len(rows)>size
        results=[{k:r[k] for k in ('code','number','recipient','revoked')} for r in rows[:size]]
        return {'items':results,'next_cursor':f"{rows[size-1]['created_at']}.{rows[size-1]['code']}" if more else None}
    @app.get('/api/certificates/page')
    def page_docs(cursor: str | None=Query(default=None,max_length=60),
                  size: int=Query(default=50,ge=1,le=100),actor=Depends(session)):
        return document_page(cursor,size)
    @app.post('/api/certificates/search')
    def search_docs(data:DocumentSearch,request:Request,actor=Depends(write_session)):
        # Request body keeps names and document numbers out of URL/access logs.
        limit(request,'staff-search',60,60,actor['id'],per_ip=False)
        return document_page(data.cursor,data.size,data.q,data.status)
    @app.post('/api/certificates',status_code=201)
    def issue(data:Certificate,actor=Depends(write_session)):
        return issue_many([data],actor)[0]
    @app.post('/api/certificates/import',status_code=201)
    def bulk(file:UploadFile=File(...),actor=Depends(write_session)):
        body=file.file.read(MAX_UPLOAD+1)
        if len(body)>MAX_UPLOAD:raise HTTPException(413,'File too large')
        book=None
        try:
            if (file.filename or '').lower().endswith('.csv'):
                rows=csv.reader(io.StringIO(body.decode('utf-8-sig')))
            elif (file.filename or '').lower().endswith('.xlsx'):
                from openpyxl import load_workbook
                validate_xlsx(body)
                book=load_workbook(io.BytesIO(body),read_only=True,data_only=False,keep_links=False)
                sheet=book.active
                if sheet.max_row and sheet.max_row>MAX_ROWS or sheet.max_column and sheet.max_column>MAX_COLUMNS:raise ValueError('Workbook dimensions exceed limits')
                rows=sheet.iter_rows(values_only=True)
            else:raise ValueError('CSV or XLSX required')
            headers=[str(x or '').strip() for x in next(rows)]
            required={'recipient','kind','issuer','purpose','issued_on'}
            if not required.issubset(headers) or len(set(headers))!=len(headers) or set(headers)-set(FIELDS):raise ValueError('Invalid headers')
            values=[]
            for index,row in enumerate(rows,2):
                if index>MAX_ROWS or len(row)>MAX_COLUMNS:raise ValueError('Workbook dimensions exceed limits')
                if not any(x is not None and x!='' for x in row):continue
                if len(values)>=500 or len(row)!=len(headers):raise ValueError('Maximum 500 complete rows')
                if any(isinstance(x,str) and x.startswith('=') for x in row):raise ValueError('Formulas not accepted')
                d=dict(zip(headers,row))
                for k in ('number','achievement'):
                    if k in d and d[k] is None:d[k]=''
                if 'disclose_name' in d and d['disclose_name'] in (None,''):d['disclose_name']=False
                if hasattr(d['issued_on'],'date'):d['issued_on']=d['issued_on'].date()
                values.append(Certificate.model_validate(d))
            if not values:raise ValueError('Empty file')
        except Exception:raise HTTPException(422,'Invalid import; use required columns, valid dates, and no formulas')
        finally:
            if book is not None:book.close()
        return {'created':issue_many(values,actor)}
    @app.post('/api/certificates/{code}/revoke')
    def revoke(code:uuid.UUID,actor=Depends(write_session)):
        if actor['role']!='admin':raise HTTPException(403,'Admin only')
        with db.connection() as c:
            find(c,code); updated=query(c,'UPDATE certificates SET revoked=1 WHERE code=? AND revoked=0',(str(code),))
            if updated.rowcount:audit(c,actor['id'],'revoke',str(code))
        return {'status':'revoked'}
    @app.get('/api/certificates/{code}/qr')
    def qr(code:uuid.UUID,request:Request,actor=Depends(session)):
        limit(request,'qr-download',60,60,actor['id'],per_ip=False)
        with db.connection() as c:row=find(c,code)
        if row['revoked']:raise HTTPException(409,'Document revoked')
        return Response(qr_image(link(code)),media_type='image/png',headers={'Content-Disposition':f'attachment; filename="{code}.png"'})
    @app.get('/api/certificates/{code}/pdf')
    def pdf(code:uuid.UUID,request:Request,actor=Depends(session)):
        limit(request,'pdf-download',30,60,actor['id'],per_ip=False)
        with db.connection() as c:row=find(c,code)
        if row['revoked']:raise HTTPException(409,'Document revoked')
        try:content=pdf_document(row,link(code),font_dir)
        except ValueError:raise HTTPException(422,'Document content exceeds PDF layout')
        return Response(content,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{code}.pdf"'})
    @app.get('/api/audit')
    def audit_log(actor=Depends(session)):
        if actor['role']!='admin':raise HTTPException(403,'Admin only')
        with db.connection() as c:return [dict(r) for r in query(c,'SELECT actor_id,action,target,happened_at FROM audit_log ORDER BY happened_at DESC LIMIT 200').fetchall()]
    @app.post('/api/verify')
    def verify(value:Lookup,request:Request):
        require_origin(request);limit(request,'verify',60,60)
        with db.connection() as c:
            row=query(c,'SELECT * FROM certificates WHERE code=?',(str(value.code),)).fetchone()
        if not row:return {'status':'not_found'}
        if row['revoked']:return {'status':'revoked'}
        result={k:row[k] for k in ('number','kind','issuer','purpose','achievement','issued_on')}
        result['recipient']=row['recipient'] if row['disclose_name'] else ' '.join(x[0]+'***' for x in row['recipient'].split())
        return {'status':'valid',**result}
    return app

app=create_app()
