import tempfile,os,threading
tmp=tempfile.TemporaryDirectory()
os.environ.update(DARYN_DATA=tmp.name,LOCAL_HTTP='1')
from app import astana_entries,entries,app,connect,generate_password_hash
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
import logging
logging.getLogger('werkzeug').disabled=True
with connect() as db:db.execute("insert into users(name,pw,admin) values('admin',?,1)",(generate_password_hash('test-password-123'),))
srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_port)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('shutil').which('chromium'))
 page=b.new_page()
 page.set_default_timeout(2000)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def visit(path,status=200):
    response=page.goto(url+path)
    assert response.status==status,(path,response.status)
    assert 'frame-ancestors' in response.headers['content-security-policy']
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),path
 def auth(name,mode='register'):
    visit('/account/'+mode)
    page.fill('[name=name]',name)
    page.fill('[name=password]','test-password-123')
    page.click('.sheet button')
    page.wait_for_url(url+('/admin/' if name=='admin' else '/'))
 for width,lang in [(360,'kk'),(768,'ru'),(1366,'en')]:
    page.set_viewport_size(dict(width=width,height=850))
    visit('/lang/'+lang)
    assert page.locator('html').get_attribute('lang')==lang
    assert page.locator('img').evaluate('e=>e.naturalWidth')>0
    page.click('[data-filter="2"]')
    assert page.locator('[data-category]:visible').count()==1
    page.fill('#search','zzzz')
    assert page.is_visible('#empty')
    assert page.locator('a[href^="https://astanadaryny.kz/"]').count()==4
    assert page.locator('#teachers article').count()==1
    if width < 1000:
        page.click('#toggle')
        assert page.is_visible('header nav')
        page.keyboard.press('Escape')
        assert not page.is_visible('header nav')
    assert page.locator('.quick a').count()==4
    print(width,lang,'OK')
 page.set_viewport_size(dict(width=360,height=800))
 visit('/admin/')
 assert page.url.endswith('/account/login')
 auth('pupil')
 visit('/admin/',403)
 assert page.request.post(url+'/admin/',form={'csrf':page.locator('header [name=csrf]').input_value(),'remove':'1'}).status==403
 assert page.request.post(url+'/account/logout').status==403
 visit('/exam/1')
 assert ';7;9;2' not in page.content()
 for i,v in enumerate([2,3,1]):page.check(f'[name="{i}"][value="{v}"]')
 page.click('.sheet button')
 assert '3 / 3' in page.inner_text('main')
 visit('/certificate/1')
 assert page.pdf().startswith(b'%PDF')
 page.click('header button')
 auth('other')
 visit('/certificate/1',404)
 page.click('header button')
 auth('admin','login')
 visit('/admin/')
 page.select_option('[name=kind]','news')
 page.fill('[name=title]','<b>Title</b>')
 page.set_input_files('[name=file]',dict(name='sample.pdf',mimeType='application/pdf',buffer=page.pdf()))
 page.click('.box button')
 assert page.locator('article h3').first.inner_text()=='<b>Title</b>'
 visit('/')
 assert page.request.get(url+'/pdf/'+str(4+len(entries)+len(astana_entries))).body().startswith(b'%PDF')
 visit('/admin/?edit='+str(4+len(entries)+len(astana_entries)))
 page.fill('[name=title]','Update')
 page.click('.box button')
 assert page.locator('article h3').first.inner_text()=='Update'
 page.on('dialog',lambda dialog:dialog.accept())
 page.locator('[data-confirm]').first.click()
 assert page.locator('article').count()==4+len(entries)+len(astana_entries)
 assert not errors,errors
 print('Access, CSRF, scoring, certificate, PDF, admin CRUD OK')
 b.close()
srv.shutdown()
