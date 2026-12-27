import time,datetime,statistics,math,sqlite3,json
from contextlib import closing
import feed,liquidity,monitor,universe,products,timing
from pathlib import Path
CN_FILE=Path(__file__).with_name('names.zh.json')
CN=json.loads(CN_FILE.read_text(encoding='utf8')) if CN_FILE.exists() else {}
WEAR={'Factory New':'崭新出厂','Minimal Wear':'略有磨损','Field-Tested':'久经沙场','Well-Worn':'破损不堪','Battle-Scarred':'战痕累累'}
def display(name):
 if name in feed.names:return feed.names[name]
 for w,cn in WEAR.items():
  if name.endswith(' ('+w+')'):return name[:-len(w)-3]+' · '+cn
 return name
def net(price):
 total=round(price*100)
 low,high=0,total
 while low<high:
  mid=(low+high+1)//2
  if mid+max(1,mid//20)+max(1,mid//10)<=total:low=mid
  else:high=mid-1
 return low
def daily(points,today):
 return {(int(t)+28800)//86400:float(c) for t,o,c,h,l in points if c and float(c)>0 and (int(t)+28800)//86400<today}
def pairs(b,s,today):
 out=[]
 for day in sorted(b):
  if day<today-97 or day+7 not in s:continue
  received=net(s[day+7])
  if received:out.append([str(datetime.date(1970,1,1)+datetime.timedelta(days=day)),round(b[day]*10000/received,2),b[day],s[day+7]])
 return out
def series(cache,name,p,today):
 return pairs(*[daily(cache.get(name+k,(0,[]))[1],today) for k in (p,'STEAM')],today)
def report():
 cache=feed.read()
 stamp,quotes=cache.get('quotes',(0,{}))
 openat,extra=cache.get('open',(0,{}))
 watch=cache['watch'][1]
 catalog=cache.get('products',(0,{}))[1]
 now=int(time.time())
 today=(now+28800)//86400
 rows=[]
 volumeCount=priceCount=0
 for name in watch:
  sold,seen,other=extra.get(name,(None,0,{}))
  known=sold!=None and 0<=now-seen<172800
  if known:volumeCount+=1
  q=quotes.get(name,{})
  if 'STEAM' not in q:continue
  st=q['STEAM']
  offers=monitor.choose(q,other,now)
  if not offers:continue
  best=offers[0]
  p=best['platform']
  if best['sellPrice']>10 and universe.gun(name):priceCount+=1
  s=daily(cache.get(name+'STEAM',(0,[]))[1],today)
  b=daily(cache.get(name+p,(0,[]))[1],today)
  h=pairs(b,s,today)
  missed=sum(point[1]>=100 for point in h)
  received=net(st['sellPrice'])
  if not received:continue
  backup=any(v['sellPrice']<best['sellPrice'] and now-(v.get('updateTime') or 0)>900 for v in offers)
  meta=catalog.get(name,{})
  rows.append(dict(name=name,icon=meta.get('icon',''),links=products.links(name,q,meta),title=display(name),cn=CN.get(name,''),offers=offers,steam=st,buy=best,net=received,cost=round(best['sellPrice']*100),
      windows=timing.summarize(b,s,today,net),samples=len(h),avg=round(statistics.mean(a[1] for a in h),2) if h else None,
      ratio=round(best['sellPrice']*10000/received,2),case=name.endswith(' Case'),gun=universe.gun(name),
      missed=missed,missRate=100*missed/len(h) if h else None,
      sold=sold,soldAt=seen,vol=liquidity.volatility(s,today),backup=backup))
 return dict(rows=sorted(rows,key=lambda r:r['ratio']),watched=len(watch),volumeCount=volumeCount,priceCount=priceCount,openat=openat,
    guns=sum(map(universe.gun,watch)),auto=cache.get('running',(0,True))[1],updated=stamp,
    status=cache.get('fault',(0,''))[1] or '已同步',cursor=cache.get('cursor',(0,0))[1],start=cache.get('lastBatch',(0,))[0])
