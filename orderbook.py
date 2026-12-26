"""Single, user-initiated Steam order check. No background harvesting."""
import threading,time,requests
from universe import ts
lock=threading.Lock()
next_check=0
def lookup(name):
 global next_check
 with lock:
  if time.time()<next_check:
   return {'error':f'请在 {int(next_check-time.time())+1} 秒后再核价'}
  next_check=time.time()+5
 try:
  r=requests.get('https://pricing.skinpricer.com/v2/public/cs2-steam-order',
                 params={'item':name},timeout=12,allow_redirects=False)
  if r.status_code==429:
   delay=r.headers.get('Retry-After','')
   with lock:next_check=time.time()+max(60,int(delay) if delay.isdigit() else 300)
   return {'error':'SkinPricer 已限流，请稍后再查'}
  if r.status_code!=200:return {'error':f'未获得订单簿（HTTP {r.status_code}）'}
  data=r.json()
  if data.get('item')!=name or data.get('market')!='steamcommunity':
   return {'error':'返回品种不一致，已忽略'}
  book=data.get('book') or {}
  stamp=ts(book.get('readAt'))
  if not stamp or stamp>time.time()+60:return {'error':'订单簿时间无效'}
  def positive(k):
   v=book.get(k)
   return v if isinstance(v,int) and v>0 else None
  ask,bid=positive('lowestAskCents'),positive('topBidCents')
  if not (ask or bid):return {'error':'此饰品暂无有效报价'}
  return dict(name=name,updateTime=stamp,ask=ask,bid=bid,
              asks=positive('lowestAskUnits'),bids=positive('topBidUnits'))
 except (requests.RequestException,ValueError,AttributeError,TypeError):
  return {'error':'订单簿暂时不可用，仍可前往 Steam 核对'}
