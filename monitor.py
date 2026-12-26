import time,threading,feed,universe,sqlite3
from contextlib import closing
def get(key,default=None):
 with closing(sqlite3.connect(feed.DB,timeout=15)) as c:
  row=c.execute('select t,v from data where k=?',(key,)).fetchone()
 return (row[0],feed.json.loads(row[1])) if row else (0,default)
def active():return get('running',True)[1] and not get('fault','')[1]
def choose(q,extra,now):
 offers=[]
 for p in feed.markets:
  options=[v for v in [q.get(p),extra.get(p)] if v and v.get('sellPrice') and v['sellPrice']>0]
  if options:
   v=max(options,key=lambda v:v.get('updateTime') or 0)
   offers.append(v)
 return sorted(offers,key=lambda v:(not 0<=now-(v.get('updateTime') or 0)<=900,v['sellPrice']))
def batch():
 now=time.time()
 if now-get('lastBatch')[0]<65:return
 watch=get('watch')[1]
 idx=get('cursor',0)[1]%10
 names=watch[idx*100:(idx+1)*100]
 feed.save('lastBatch',idx)
 result=feed.api('v1/price/batch',marketHashNames=names)
 if not result:raise ValueError('批次没有数据')
 quotes=get('quotes',{})[1]
 quotes={n:q for n,q in quotes.items() if n in watch}
 for row in result:
  n=row['marketHashName']
  if n not in names:continue
  q={v['platform']:v for v in row['dataList'] if v['platform'] in feed.markets+['STEAM'] and (v.get('sellPrice') or 0)>0}
  if 'STEAM' in q:quotes[n]=q
 feed.save('quotes',quotes)
 feed.save('cursor',(idx+1)%10)
 feed.save('state','已同步')
def history():
 cooldown={}
 while True:
  if not active():time.sleep(4);continue
  try:
   now=time.time()
   quotes=get('quotes',{})[1]
   extra=get('open',{})[1]
   watch=set(get('watch')[1])
   with closing(sqlite3.connect(feed.DB)) as c:times=dict(c.execute('select k,t from data'))
   jobs=[]
   for n,q in quotes.items():
    if n not in watch or 'STEAM' not in q:continue
    sold,seen,other=extra.get(n,(0,0,{}))
    offers=choose(q,other,now)
    if not offers:continue
    buy=offers[0]
    age=now-(q['STEAM'].get('updateTime') or 0)
    for p in ['STEAM',buy['platform']]:
     updated=times.get(n+p,0)
     if now-updated<86400 or cooldown.get((n,p),0)>now:continue
     jobs.append(((updated>0,age>3600,(sold or 0)<20,buy['sellPrice']<=10,updated,-(sold or 0),n,p!='STEAM'),n,p))
   for _,n,p in sorted(jobs)[:24]:
    if not active():break
    try:
     a=feed.api('item/v1/kline',marketHashName=n,platform=p,type=2)
    except (feed.requests.Timeout,feed.requests.ConnectionError) as exc:
     cooldown[n,p]=time.time()+1800
     feed.save('historyDelay',type(exc).__name__)
     time.sleep(30)
     break
    if a:feed.save(n+p,a[-110:])
    else:cooldown[n,p]=time.time()+21600
    time.sleep(.56)
   if not jobs:time.sleep(15)
  except Exception as e:
   fail(e)
def fail(e):
 feed.save('fault',str(e)[:70] if type(e)==ValueError else '同步暂停 '+type(e).__name__)
def main():
 threading.Thread(target=history,daemon=True).start()
 while True:
  if active():
   try:batch()
   except (feed.requests.Timeout,feed.requests.ConnectionError) as e:
    feed.save('batchDelay',type(e).__name__)
    feed.save('cursor',(get('cursor',0)[1]+1)%10)
   except Exception as e:fail(e)
   if time.time()-max(get('open')[0],get('openTry')[0])>=330:
    feed.save('openTry',True)
    try:
     data=universe.loadraw()
     if len(data)>1000:universe.snapshot(data,get('watch')[1])
    except Exception:pass
  elif get('manual',False)[1] and not get('fault','')[1]:
   try:batch()
   except Exception as e:fail(e)
   feed.save('manual',False)
  time.sleep(3)
if __name__=='__main__':
 import socket
 guard=socket.socket()
 guard.bind(('127.0.0.1',18765))
 main()
