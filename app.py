import os,sqlite3,secrets,time,re,getpass
from datetime import date
from urllib.parse import urlsplit
from flask import Flask,request,session,g,render_template,redirect,abort,send_file
from werkzeug.security import generate_password_hash,check_password_hash
from pathlib import Path
from io import BytesIO
app=Flask(__name__)
root=Path(os.getenv("DARYN_DATA",app.instance_path))
root.mkdir(mode=0o700,parents=True,exist_ok=True)
key=root/'key'
if not key.exists():
    try:
        with key.open('xb') as f:f.write(os.urandom(32))
    except FileExistsError:pass
app.config.update(SECRET_KEY=key.read_bytes(),SESSION_COOKIE_SECURE=os.getenv('LOCAL_HTTP')!='1',
    SESSION_COOKIE_SAMESITE='Lax',PERMANENT_SESSION_LIFETIME=7200,MAX_CONTENT_LENGTH=4_500_000,MAX_FORM_MEMORY_SIZE=4_500_000)
def connect():
    db=sqlite3.connect(root/'portal.db',timeout=10)
    db.row_factory=sqlite3.Row
    return db
from sections import sections,entries,astana_entries
groups=['events','news','documents','results','exam',*sections]
subjects=['Математика|Математика|Mathematics','Физика|Физика|Physics','Информатика|Информатика|Computer science','Химия және биология|Химия и биология|Chemistry & biology','Тілдер және әдебиет|Языки и литература|Languages & literature','Тарих және география|История и география|History & geography']
def translate(s):
    parts=s.split('|')
    return parts[g.lang] if len(parts)==3 else s
def init():
    db=connect()
    with db:
        db.executescript("""
        create table if not exists users(id integer primary key,name text unique,pw text,admin integer default 0,token text);
        create unique index if not exists single_owner on users(admin) where admin=1;
        create table if not exists items(id integer primary key autoincrement,kind text,title text,body text,day text,url text,subject integer,pdf blob);
        create table if not exists scores(id integer primary key,uid integer,title text,score integer,total integer,day text,code text unique);
        create table if not exists hits(ip text,t integer);
        create table if not exists setup(id integer primary key);
        """)
        if db.execute('insert or ignore into setup values(1)').rowcount:
            for i,body in enumerate(['3x + 7 = 28. x = ?;5;7;9;2\n2, 6, 12, 20, ?;28;32;30;3\n√144 + 3² = ?;21;15;24;1',
            'v = 12 m/s, t = 5 s. s = ?;17 m;60 m;7 m;2\nm = 3 kg, a = 4 m/s². F = ?;12 N;7 N;1 N;1',
            '1011₂ = ?₁₀;9;10;11;3\nPython: len([0, 1, 2]) = ?;2;3;4;2']):
                db.execute("insert into items(kind,title,body,subject) values('exam',?,?,?)",('|'.join(a+' · 01' for a in subjects[i].split('|')),body,i))
        if db.execute('insert or ignore into setup values(2)').rowcount:
            for k,title,body,*slug in entries:
                url=''
                db.execute("insert into items(kind,title,body,day,url,subject) values(?,?,?,'',?,0)",(k,title,body,url))
        if db.execute('insert or ignore into setup values(3)').rowcount:
            for k,title,body,path in astana_entries:
                url=''
                db.execute("insert into items(kind,title,body,day,url,subject) values(?,?,?,'',?,0)",(k,title,body,url))
        if db.execute('insert or ignore into setup values(4)').rowcount:
            db.execute("update items set url='' where url like 'https://astanadaryny.kz/%' or url like 'https://darynatyrau.kz/%'")
    db.close()
init()
@app.cli.command('admin')
def admin():
    pw=getpass.getpass('Admin password (12+): ')
    if len(pw)<12 or pw!=getpass.getpass('Repeat: '):raise ValueError('Invalid password')
    with connect() as db:db.execute("insert into users(name,pw,admin) values('admin',?,1) on conflict(name) do update set pw=excluded.pw, token=null",(generate_password_hash(pw),))
@app.before_request
def before():
    g.db=connect()
    g.lang={'kk':0,'ru':1,'en':2}.get(session.get('lang'),0)
    g.user=g.db.execute('select * from users where token=?',(session.get('token'),)).fetchone()
    if request.method=='POST' and (not session.get('csrf') or request.form.get('csrf')!=session['csrf']):abort(403)
    session.setdefault('csrf',secrets.token_urlsafe())
@app.teardown_request
def close(e):
    if 'db' in g:g.db.close()
@app.after_request
def protect(r):
    r.headers.update({'Content-Security-Policy':"default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",'X-Content-Type-Options':'nosniff','Cache-Control':'no-store','Referrer-Policy':'no-referrer'})
    return r
def page(**kw):
    return render_template('portal.html',t=translate,sections=sections,subjects=subjects,groups=groups,**kw)
def guard(admin=False):
    if not g.user or (admin and (g.user['name']!='admin' or g.user['admin']!=1)):abort(403)
@app.get('/lang/<lang>')
def language(lang):
    if lang not in ['kk','ru','en']:abort(404)
    session['lang']=lang
    return redirect('/')
@app.get('/')
def home():
    return page(home=True,items=g.db.execute('select id,kind,title,case when kind!="exam" then body end body,day,url,subject,pdf is not null attached from items order by day,id').fetchall())
@app.route('/account/<mode>',methods=['GET','POST'])
def account(mode):
    if mode not in ('login','register','logout'):abort(404)
    if request.method=='GET':
        if mode=='logout':abort(405)
        return page(mode=mode)
    db=g.db
    if mode=='logout':
        with db:db.execute('update users set token=null where token=?',(session.get('token'),))
        session.clear()
        return redirect('/')
    ip=request.remote_addr
    with db:
        db.execute('delete from hits where t<?',(time.time()-300,))
        if db.execute('select count(*) from hits where ip=?',(ip,)).fetchone()[0]>=25:abort(429)
        db.execute('insert into hits values(?,?)',(ip,time.time()))
    name=request.form['name'].strip().lower()
    pw=request.form['password']
    if not re.fullmatch('[a-z0-9_]{3,32}',name) or not 12<=len(pw)<=128:abort(400)
    with db:
        if mode=='register':
            if name=='admin':abort(409)
            try:db.execute('insert into users(name,pw) values(?,?)',(name,generate_password_hash(pw)))
            except sqlite3.IntegrityError:abort(409)
        u=db.execute('select * from users where name=?',(name,)).fetchone()
        if not u or not check_password_hash(u['pw'],pw):return page(mode=mode,failed=True),401
        token=secrets.token_urlsafe()
        db.execute('update users set token=? where id=?',(token,u['id']))
    lang=session.get('lang','kk')
    session.clear()
    session.update(lang=lang,token=token)
    session.permanent=True
    if name=="admin" and u["admin"]:return redirect("/admin/")
    return redirect('/')
def questions(body):
    rows=[[x.strip() for x in line.split(';')] for line in body.strip().splitlines()]
    if not 1<=len(rows)<=100 or any(len(r)!=5 or not all(r) or r[-1] not in ('1','2','3') for r in rows):abort(400)
    return rows
@app.route('/exam/<int:i>',methods=['GET','POST'])
def exam(i):
    if not g.user:return redirect('/account/login')
    with g.db:
        if request.method=='POST':g.db.execute('begin immediate')
        item=g.db.execute("select * from items where id=? and kind='exam'",(i,)).fetchone()
        if not item:abort(404)
        q=questions(item['body'])
        if request.method=='GET':
            session['attempt']=secrets.token_urlsafe()
            session['exam']=i
            return page(exam=item,q=q)
        if session.get('exam')!=i or request.form.get('attempt')!=session.get('attempt'):abort(409)
        answers=[request.form.get(str(j)) for j in range(len(q))]
        if any(a not in ('1','2','3') for a in answers):abort(400)
        score=sum(a==r[-1] for a,r in zip(answers,q))
        g.db.execute('insert or ignore into scores(uid,title,score,total,day,code) values(?,?,?,?,?,?)',(g.user['id'],item['title'],score,len(q),date.today().isoformat(),session.pop('attempt')))
    return redirect('/scores')
@app.get('/scores')
def scores():
    guard()
    return page(history=True,rows=g.db.execute('select * from scores where uid=? order by id desc',(g.user['id'],)).fetchall())
@app.get('/certificate/<int:i>')
def certificate(i):
    guard()
    row=g.db.execute('select * from scores where id=? and uid=?',(i,g.user['id'])).fetchone()
    if not row:abort(404)
    return page(cert=row)
@app.get('/pdf/<int:i>')
def pdf(i):
    row=g.db.execute('select pdf from items where id=?',(i,)).fetchone()
    if not row or not row[0]:abort(404)
    return send_file(BytesIO(row[0]),as_attachment=True,download_name=f'daryn-{i}.pdf')
@app.route('/admin/',methods=['GET','POST'])
def panel():
    if not g.user and request.method=='GET':return redirect('/account/login')
    guard(True)
    db=g.db
    if request.method=='GET':
        return page(panel=True,items=db.execute('select id,title,kind from items order by id desc').fetchall(),edit=db.execute('select * from items where id=?',(request.args.get('edit'),)).fetchone(),rows=db.execute('select name,title,score,total,day from scores join users on users.id=uid order by scores.id desc limit 100').fetchall())
    f=request.form
    with db:
        db.execute('begin immediate')
        if 'remove' in f:
            db.execute('delete from items where id=?',(f['remove'],))
            return redirect('/admin/')
        k,title,body,day,url,subject=[f[x].strip() for x in ('kind','title','body','day','url','subject')]
        if k not in groups or not 1<=len(title)<=200 or len(body)>30000 or subject not in list('012345'):abort(400)
        if k=='exam':questions(body)
        if day or k=='events':
            try:date.fromisoformat(day)
            except ValueError:abort(400)
        if url:
            try:
                if not url.startswith('https://') or not urlsplit(url).hostname:abort(400)
            except ValueError:abort(400)
        old=db.execute('select * from items where id=?',(f['id'],)).fetchone()
        if f['id'] and not old:abort(409)
        pdf=old['pdf'] if old else None
        if request.files.get('file'):
            pdf=request.files['file'].read()
            if not pdf.startswith(b'%PDF-') or len(pdf)>4000000:abort(400)
        if old:db.execute('delete from items where id=?',(old['id'],))
        db.execute('insert into items(kind,title,body,day,url,subject,pdf) values(?,?,?,?,?,?,?)',(k,title,body,day,url,int(subject),pdf))
    return redirect('/admin/')
@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(413)
@app.errorhandler(429)
def error(e):return page(error=e.code),e.code

@app.get('/hero.webp')
def hero():
    return send_file(Path(app.root_path)/'assets'/'hero-students.webp')
