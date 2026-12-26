import os,time,json,sqlite3,requests,threading
from pathlib import Path
from contextlib import closing
DB=Path(__file__).with_name('quotes.sqlite')
cases='Recoil:反冲|Fracture:裂空|Revolution:变革|Dreams & Nightmares:梦魇|Kilowatt:千瓦|Fever:发烧|Gallery:画廊|Snakebite:蛇噬|Prisma:棱彩|Prisma 2:棱彩 2 号|Danger Zone:头号特训|Clutch:命悬一线|Horizon:地平线|Spectrum 2:光谱 2 号|Spectrum:光谱|Gamma 2:伽玛 2 号|Gamma:伽玛|Chroma 3:幻彩 3 号|Chroma 2:幻彩 2 号|Falchion:弯曲猎手'
names={a+' Case':b+'武器箱' for a,b in (x.split(':') for x in cases.split('|'))}
for gun,cn in [('AK-47 | Redline','AK-47 红线'),('AK-47 | Slate','AK-47 墨岩'),('AWP | Atheris','AWP 树蝰'),('USP-S | Cortex','USP-S 脑洞大开'),('AK-47 | Case Hardened','AK-47 表面淬火'),('Glock-18 | Vogue','格洛克 18 Vogue')]:
 names[gun+' (Field-Tested)']=cn+' · 久经沙场'
markets=['BUFF','YOUPIN','C5','HALOSKINS']
def db():
 c=sqlite3.connect(DB,timeout=10)
 c.execute('create table if not exists data(k text primary key,t int,v text)')
 return c
def save(k,v):
 with closing(db()) as c:
  c.execute('insert or replace into data values(?,?,?)',(k,int(time.time()),json.dumps(v,ensure_ascii=False)))
  c.commit()
def read():
 with closing(db()) as c:return {k:(t,json.loads(v)) for k,t,v in c.execute('select * from data')}
def api(path,**body):
 key=os.environ.get('STEAMDT_API_KEY')
 if not key:raise ValueError('未配置本机密钥')
 r=requests.post('https://open.steamdt.com/open/cs2/'+path,headers={'Authorization':'Bearer '+key},json=body,timeout=15,allow_redirects=False)
 if r.status_code==429:raise ValueError('配额已用完，请等待下个窗口')
 if r.status_code!=200:raise ValueError('HTTP '+str(r.status_code))
 obj=r.json()
 if not obj.get('success'):
  msg=str(obj.get('errorMsg'))
  if any(x in msg for x in ['配额','频率','上限','限流']):raise ValueError('配额限制，请等待下个窗口')
  if any(x in msg.lower() for x in ['key','凭证','授权']):raise ValueError('请确认本机密钥')
  raise ValueError('服务错误 '+str(obj.get('errorCode')))
 return obj['data']
lock=threading.Lock()
