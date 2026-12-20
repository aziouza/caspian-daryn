from playwright.sync_api import sync_playwright
import sys,base64,json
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
  page.wait_for_selector('#teachers article')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert page.locator('.practice').count()==3
  assert page.locator('img').evaluate('e=>e.naturalWidth')>0
  page.click('[data-filter="2"]')
  assert page.locator('[data-category]:visible').count()==1
  page.click('[data-filter="0"]')
  for i,answers in enumerate([[1,2,0],[1,0],[2,1]]):
   page.click(f'[data-test="{i}"]')
   for j,a in enumerate(answers):page.check(f'[name=q{j}][value="{a}"]')
   page.click('dialog form button')
   assert str(len(answers))+' / '+str(len(answers)) in page.inner_text('.cert')
   page.fill('dialog input','Али')
   assert page.pdf().startswith(b'%PDF')
   page.click('#close')
  page.reload()
  assert page.locator('#history article').count()==3
  page.on('dialog',lambda d:d.accept())
  page.click('#clear')
  assert page.locator('#history article').count()==0
  assert not errors and not posts,(errors,posts)
  print(width,'OK')
 page.goto(base+'admin/')
 assert not page.is_visible('#entry')
 def mock(route):
  req=route.request
  if req.url.endswith('/user'):
   body={'id':355065725 if req.headers.get('authorization')=='Bearer demo-owner' else 99}
  elif req.method=='GET':
   body={'content':base64.b64encode(open('data/content.json','rb').read()).decode(),'sha':'demo'}
  else:
   assert req.method=='PUT' and req.post_data_json['branch']=='main'
   body={'content':{'sha':'saved'}}
  route.fulfill(json=body,headers={'Access-Control-Allow-Origin':'*'})
 page.route('https://api.github.com/**',mock)
 page.fill('#token','demo-visitor');page.click('#connect')
 page.wait_for_function("!document.querySelector('#connect').disabled")
 assert not page.is_visible('#entry')
 page.fill('#token','demo-owner');page.click('#connect')
 page.wait_for_selector('#entry')
 page.select_option('#category','teachers')
 page.fill('#title','Test')
 page.click('#entry button[type=submit]')
 assert page.is_enabled('#publish')
 page.click('#disconnect')
 assert not page.is_visible('#entry')
 assert not errors,errors
 print('Admin mock OK')
