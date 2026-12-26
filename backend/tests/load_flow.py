"""Bounded real HTTP load smoke test. Only a fresh disposable DB is permitted."""
import concurrent.futures, json, math, os, socket, tempfile, threading, time, uuid
from pathlib import Path
import httpx, uvicorn
from app.main import create_app
from app.security import password_hash

def benchmark(label,count,workers,operation):
    def sample(i):
        start=time.perf_counter()
        result=operation(i)
        return (time.perf_counter()-start)*1000,result
    start=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        results=list(pool.map(sample,range(count)))
    elapsed=time.perf_counter()-start
    times=sorted(x[0] for x in results)
    counts={}
    for _,result in results:counts[str(result)]=counts.get(str(result),0)+1
    print('LOAD_RESULT '+json.dumps({'case':label,'requests':count,'concurrency':workers,
        'p50_ms':round(times[math.ceil(count*.5)-1],2),'p95_ms':round(times[math.ceil(count*.95)-1],2),
        'max_ms':round(times[-1],2),'requests_per_second':round(count/elapsed,2),'statuses':counts}),flush=True)
    return counts

def main():
    with tempfile.TemporaryDirectory() as temp:
        sock=socket.socket();sock.bind(('127.0.0.1',0))
        origin=f'http://127.0.0.1:{sock.getsockname()[1]}'
        url=os.getenv('LOAD_DATABASE_URL','sqlite:///'+str(Path(temp)/'load.sqlite'))
        app=create_app(url,origin,False)
        db=app.state.db; db.init()
        uid=str(uuid.uuid4());password='synthetic-load-only-password!'
        codes=[]
        with db.connection() as c:
            if db.query(c,'SELECT COUNT(*) AS n FROM staff').fetchone()['n'] or db.query(c,'SELECT COUNT(*) AS n FROM certificates').fetchone()['n']:
                raise RuntimeError('LOAD_DATABASE_URL must be a fresh disposable database')
            db.query(c,'INSERT INTO staff(id,username,password_hash,role) VALUES(?,?,?,?)',(uid,'load-admin',password_hash(password),'admin'))
            for i in range(500):
                code=str(uuid.uuid4());codes.append(code)
                db.query(c,'INSERT INTO certificates(code,number,recipient,kind,issuer,purpose,achievement,issued_on,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(code,f'LOAD-{i}','Synthetic Person','certificate','CI','Load test','','2026-12-21',uid,i))
        server=uvicorn.Server(uvicorn.Config(app,access_log=False,log_level='warning'))
        t=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);t.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            assert server.started
            with httpx.Client(base_url=origin,timeout=20,trust_env=False,headers={'Origin':origin},limits=httpx.Limits(max_connections=20,max_keepalive_connections=20)) as c:
                login=c.post('/api/login',json={'username':'load-admin','password':password});assert login.status_code==200
                def listing(i):
                    r=c.get('/api/certificates')
                    assert r.status_code==200 and len(r.json())==200
                    return r.status_code
                def search(i):
                    number=f'LOAD-{400+i}'
                    r=c.post('/api/certificates/search',json={'q':number,'status':'valid','size':100},headers={'X-CSRF-Token':login.json()['csrf']})
                    assert r.status_code==200 and any(x['number']==number for x in r.json()['items'])
                    assert all(set(x)=={'code','number','recipient','revoked'} for x in r.json()['items'])
                    return r.status_code
                def verify(i):
                    r=c.post('/api/verify',json={'code':codes[i]})
                    assert r.status_code==200 and r.json()['status']=='valid' and r.json()['recipient']=='S*** P***'
                    return r.status_code
                def issue(i):
                    r=c.post('/api/certificates',json={'number':'LOAD-RACE','recipient':'Synthetic Person','kind':'certificate','issuer':'CI','purpose':'Race','issued_on':'2026-12-21'},headers={'X-CSRF-Token':login.json()['csrf']})
                    assert r.status_code in (201,409)
                    return r.status_code
                assert benchmark('staff-list',200,20,listing)=={'200':200}
                assert benchmark('staff-search',40,8,search)=={'200':40}
                assert benchmark('public-verify',50,10,verify)=={'200':50}
                assert benchmark('duplicate-write',10,10,issue)=={'201':1,'409':9}
            print('PASS: bounded real HTTP load; 500 synthetic records; no unexpected status or duplicate write')
        finally:
            server.should_exit=True;t.join(5);sock.close()

if __name__=='__main__':main()
