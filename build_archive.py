import json,re,html,collections,pathlib
from lxml import html as parser
def clean(s):
 s=html.unescape(s)
 s=re.sub(r'(?i)(?:\b(?:https?://|www\.|mailto:|tel:)|[\w.+-]+@|\b[\w.-]+\.(?:kz|ru|com|org|net|gl|be|ly|me|edu|io|cc|to|link|site)\b)\S*',' ',s)
 s=re.sub(r'(?<!\d)(?:\+7|8)(?:[\s().-]*\d){10}(?!\d)',' ',s)
 s=re.sub(r'\[(?:/?(?:gallery|caption|embed|vc_\w+|pdf-embedder|elementor-template))[^\]]*\]','',s)
 return '\n'.join(x for line in s.splitlines() if (x:=' '.join(line.split())))
def plain(src):
 src=''.join(c for c in src if ord(c)>=32 or c.isspace())
 tree=parser.fragment_fromstring(src or ' ',create_parent='div')
 for x in tree.xpath('.//style|.//script|.//noscript|.//svg|.//iframe'):x.drop_tree()
 for x in tree.iter():
  if x.tag in ['br','p','div','li','h1','h2','h3','h4','tr','section']:x.tail='\n'+(x.tail or '')
  if x.tag in ['td','th']:x.tail=' · '+(x.tail or '')
 return clean(tree.text_content())
rows={}
from urllib.request import urlopen
from time import sleep
def add(src,k,kind):
 host=['darynatyrau.kz','astanadaryny.kz'][src]
 n=1
 while True:
  with urlopen(f'https://{host}/wp-json/wp/v2/{kind}?per_page=100&_fields=id,title,content,date&page={n}',timeout=60) as response:
   batch=json.load(response)
   pages=int(response.headers['X-WP-TotalPages'])
  for x in batch:
   title=clean(x['title']['rendered'])
   body=plain(x.get('content',{}).get('rendered',''))
   rows[src,x['id']]=[src,k,x['date'][:10],title or str(x['id']),body]
  if n>=pages:break
  n+=1
  sleep(1)
for i in range(2):
 add(i,0,'pages')
 add(i,1,'posts')
for j,k in enumerate(['doc','teacher','pupil','sotrudnik']):add(1,j+2,k)
data=sorted(rows.values(),key=lambda x:x[2],reverse=True)
from pathlib import Path
p=Path('static/archive.json')

for row in data:
 for i in [3,4]:
  row[i]=re.sub(r'(?i)(?:https?\s*:|www\.|[\w.-]+\.(?:kz|com|org|ru|net)\b)\S*','',row[i])
p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
print(sum(not r[4].strip() for r in data))
