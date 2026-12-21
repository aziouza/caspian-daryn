from playwright.sync_api import sync_playwright
import sys
base=sys.argv[1]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('shutil').which('chromium'))
 for width,file in [(360,'index.html'),(768,'ru.html'),(1380,'en.html')]:
  page=b.new_page(viewport={'width':width,'height':850})
  page.set_default_timeout(7000)
  errors=[];posts=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('request',lambda r:posts.append(r.method) if r.method!='GET' else None)
  page.goto(base+file)
  page.wait_for_selector('#teachers article',state='attached')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert page.locator('.practice').count()==6
  assert page.locator('.hero img').evaluate('e=>e.naturalWidth')>0
  assert page.locator('.logo img').evaluate('e=>e.naturalWidth')==640
  assert page.locator('.section-trigger').count()==32
  page.wait_for_selector('#schedule .planner')
  page.click('#schedule .month button:last-child')
  page.click('#schedule .month button:first-child')
  if page.locator('#schedule [data-day="2026-12-05"]').count():
   page.click('#schedule [data-day="2026-12-05"]')
   assert page.locator('#schedule .plan-row').count()==4
   page.click('#schedule [data-day="2026-12-05"]')
   page.click('#schedule .plan-more')
   assert page.locator('#schedule .plan-row').count()==13
  page.fill('#topic','ProEco')
  assert page.locator('.directory a:visible').count()==1
  assert page.is_visible('#science')
  page.fill('#topic','')
  assert page.locator('.directory a:visible').count()==30
  for link in page.locator('.directory a').all():
   key=link.get_attribute('href')
   for control in (link,page.locator(key+' .section-trigger')):
    control.click()
    assert page.locator('dialog').is_visible()
    assert page.inner_text('#dialog-title')==link.inner_text()
    page.wait_for_selector('.entries > *')
    page.keyboard.press('Escape')
  page.click('[data-filter="2"]')
  assert page.locator('[data-category]:visible').count()==1
  page.click('[data-filter="0"]')
  for i,answers in enumerate([[1,2,0],[1,0],[2,1],[1,0],[2,0],[1,2]]):
   page.click(f'[data-test="{i}"]')
   for j,a in enumerate(answers):page.check(f'[name=q{j}][value="{a}"]')
   page.click('dialog form button')
   assert str(len(answers))+' / '+str(len(answers)) in page.inner_text('.cert')
   page.fill('dialog input','Али')
   assert page.pdf().startswith(b'%PDF')
   page.click('#close')
  page.reload()
  assert page.locator('#history article').count()==6
  page.on('dialog',lambda d:d.accept())
  page.click('#clear')
  assert page.locator('#history article').count()==0
  assert not errors and not posts,(errors,posts)
  print(width,'OK')
  assert page.locator('a[href*="admin/"],a[href*="certificates/"]').count()==0
 for path in ('admin/', 'admin/index.html', 'admin/editor.js', 'certificates/index.html', 'certificates/admin.js'):
  response=page.request.get(base+path)
  assert response.status==404,(path,response.status)
 print('Public pages exclude staff tools')
 b.close()
