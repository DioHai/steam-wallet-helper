import time,json,calendar,requests,feed,math
URL='https://api-v2.openskin.dev/v1/prices/all'
def ts(s):
 try:return calendar.timegm(time.strptime(s[:19],'%Y-%m-%dT%H:%M:%S'))
 except (ValueError,TypeError):return 0
def slim(data):
 out={}
 for name,row in data.items():
  steam=row.get('steam') or {}
  sales=steam.get('volume_24h')
  seen=ts(steam.get('updated_at'))
  quotes={}
  for key,p in [('buff','BUFF'),('youpin','YOUPIN')]:
   v=row.get(key) or {}
   n=v.get('native_currency') or {}
   if n.get('code')=='CNY' and (n.get('ask') or 0)>0 and v.get('ask_volume'):
    quotes[p]=dict(platform=p,sellPrice=n['ask'],sellCount=v['ask_volume'],updateTime=ts(v.get('updated_at')),source='OpenSkin')
  if quotes or sales:out[name]=[sales,seen,quotes]
 return out
weapons=set('AK-47|AUG|AWP|CZ75-Auto|Desert Eagle|Dual Berettas|FAMAS|Five-SeveN|G3SG1|Galil AR|Glock-18|M249|M4A1-S|M4A4|MAC-10|MAG-7|MP5-SD|MP7|MP9|Negev|Nova|P2000|P250|P90|PP-Bizon|R8 Revolver|SCAR-20|SG 553|SSG 08|Sawed-Off|Tec-9|UMP-45|USP-S|XM1014|Zeus x27'.split('|'))
def gun(n):return n.split(' | ')[0].replace('StatTrak™ ','').replace('Souvenir ','') in weapons
def pick(items):
 def rank(n):
  sold,stamp,offers=items[n]
  price=min(v['sellPrice'] for v in offers.values())
  return (price<=10, -(sold or 0),-stamp,n)
 guns=sorted([n for n,(v,t,q) in items.items() if gun(n) and q and v and time.time()-t<172800 and 'Case Hardened' not in n],key=rank)
 return list(dict.fromkeys(list(feed.names)+guns))[:1000]
class Catalog(dict):
 pass
def loadraw():
 r=requests.get(URL,timeout=45,headers={'Accept-Encoding':'gzip'},allow_redirects=False)
 if r.status_code!=200:raise ValueError('OpenSkin HTTP '+str(r.status_code))
 raw=r.json()['data']
 items=Catalog(slim(raw))
 items.raw={n:{'links':v.get('links'),'icon_url':v.get('icon_url')} for n,v in raw.items()}
 return items
def snapshot(items,watch):
 feed.save('open',{n:items[n] for n in watch if n in items})
 if hasattr(items,'raw'):
  import products
  products.store(items.raw,watch)
  items.raw={}
if __name__=='__main__':
 if 'watch' in feed.read():raise SystemExit('已有监控名单，已保留现有配置。')
 items=loadraw()
 watch=pick(items)
 if not watch:raise SystemExit('没有可用商品')
 feed.save('watch',watch)
 snapshot(items,watch)
 print(len(watch),sum(map(gun,watch)))
