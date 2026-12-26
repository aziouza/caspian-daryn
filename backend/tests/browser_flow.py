"""Real-browser synthetic smoke test; no external network or student data."""
import os, socket, tempfile, threading, time, uuid
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright
from app.main import create_app
from app.security import password_hash
from app.mfa import new_seed, code_at, encrypt_seed, cipher
from cryptography.fernet import Fernet

with tempfile.TemporaryDirectory() as tmp:
    sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    origin=f'http://127.0.0.1:{port}'
    key=Fernet.generate_key().decode();seed=new_seed();uid=str(uuid.uuid4())
    app=create_app('sqlite:///'+str(Path(tmp)/'browser.sqlite'),origin,False,mfa_key=key)
    db=app.state.db;db.init()
    password='synthetic-browser-only-passphrase!'
    with db.connection() as c:
        db.query(c,'INSERT INTO staff(id,username,password_hash,role) VALUES(?,?,?,?)',(uid,'browser-admin',password_hash(password),'admin'))
        db.query(c,'INSERT INTO staff_mfa VALUES(?,?,?)',(uid,encrypt_seed(cipher(key),seed),-1))
        for i in range(55):
            db.query(c,'INSERT INTO certificates(code,number,recipient,kind,issuer,purpose,achievement,issued_on,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                     (str(uuid.UUID(int=i+1)),f'BROWSER-PAGE-{i:02d}','Synthetic Student','certificate','Demo','Test','','2026-12-21',uid,1))
    server=uvicorn.Server(uvicorn.Config(app,access_log=False,log_level='warning'))
    thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);thread.start()
    try:
        for _ in range(100):
            if server.started:break
            time.sleep(.05)
        assert server.started
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('TEST_CHROMIUM_PATH') or None)
            context=browser.new_context(viewport={'width':390,'height':844})
            page=context.new_page();errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            with page.expect_response(lambda r: r.url.endswith('/api/session')):
                page.goto(origin+'/admin/')
            page.locator('#signin [name=username]').fill('browser-admin')
            page.locator('#signin [name=password]').fill(password)
            page.locator('#signin [name=otp]').fill(code_at(seed,int(time.time())//30))
            page.locator('#signin button').click()
            page.locator('#workspace').wait_for(state='visible')
            for name,value in {'number':'BROWSER-TEST-001','recipient':'Сынақ Оқушы','issuer':'Demo Center','purpose':'Demo olympiad','issued_on':'2026-12-21'}.items():
                page.locator('#issue [name='+name+']').fill(value)
            page.locator('#issue button').click()
            issued=page.locator('#records tr').filter(has_text='BROWSER-TEST-001')
            issued.wait_for()
            page.locator('#nextPage').click()
            page.get_by_text('2-бет',exact=True).wait_for()
            assert page.locator('#records tr').count()==6
            page.locator('#previousPage').click()
            issued.wait_for()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('#documentQuery').fill('BROWSER-TEST-001')
            with page.expect_response(lambda r: r.url.endswith('/api/certificates/search') and r.request.method=='POST'):
                page.locator('#documentSearch button[type=submit]').click()
            page.locator('#records tr').filter(has_text='BROWSER-TEST-001').wait_for()
            page.wait_for_function("document.querySelectorAll('#records tr').length===1")
            assert page.locator('#nextPage').is_disabled()
            assert page.locator('#documentQuery').input_value()=='BROWSER-TEST-001'
            assert 'BROWSER-TEST-001' not in page.url
            page.locator('#documentStatus').select_option('revoked')
            page.locator('#documentSearch button[type=submit]').click()
            page.get_by_text('Құжат табылмады.',exact=True).wait_for()
            page.locator('#resetSearch').click()
            issued.wait_for()
            path=issued.locator('a').first.get_attribute('href')
            code=path.split('/')[-2]
            assert page.request.get(origin+path).body().startswith(b'\x89PNG')
            assert page.request.get(origin+path.replace('/qr','/pdf')).body().startswith(b'%PDF')
            verifier=browser.new_page()
            verifier.goto(origin+'/verify/#code='+code)
            verifier.locator('#results dd').first.wait_for()
            assert verifier.locator('.brand img').evaluate('e=>e.complete && e.naturalWidth>0')
            assert 'С*** О***' in verifier.locator('#results').inner_text()
            page.on('dialog',lambda d:d.accept())
            issued.locator('button').click()
            page.get_by_text('Құжат жойылды.',exact=True).wait_for()
            verifier.reload();verifier.get_by_text('Жойылған',exact=True).wait_for()
            assert verifier.locator('#results dd').count()==0
            page.locator('#logout').click();page.locator('#login').wait_for(state='visible')
            assert not errors,errors
            browser.close()
            print('PASS: mobile admin UI, search/filter, issue, QR and PDF, original logo, public verification, revoke, logout')
    finally:
        server.should_exit=True;thread.join(5);sock.close()
