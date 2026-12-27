import sys,os,time,datetime,threading,statistics
from pathlib import Path
root=Path(__file__).resolve().parent

import uvicorn
from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import feed,liquidity
import monitor,ranking,json
import orderbook,walletfx,journal,products
from fastapi.middleware.gzip import GZipMiddleware
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(journal.router)
app.include_router(products.router)
app.add_middleware(GZipMiddleware,minimum_size=1500,compresslevel=3)
@app.middleware('http')
async def local(req:Request,handler):
 if req.headers.get('host') not in ('127.0.0.1:8765','localhost:8765'):return JSONResponse({},403)
 if req.method=='POST' and req.headers.get('origin')!='http://'+req.headers['host']:return JSONResponse({},403)
 res=await handler(req)
 res.headers.setdefault('Cache-Control','no-store')
 return res
@app.post('/book')
def book(name:str):
 if name not in monitor.get('watch',[])[1]:return JSONResponse({'error':'仅支持监控名单内的饰品'},404)
 result=orderbook.lookup(name)
 if 'error' not in result:result['fx']=walletfx.rate()
 return result
@app.get('/data')
def data():
 return JSONResponse(ranking.report())
@app.get('/history')
def history(name:str,platform:str):
 if name not in monitor.get('watch')[1] or platform not in feed.markets:return []
 cache={name+p:monitor.get(name+p,[]) for p in (platform,'STEAM')}
 return ranking.series(cache,name,platform,(int(time.time())+28800)//86400)
@app.post('/auto/{enabled}')
def auto(enabled:bool):
 feed.save('running',enabled)
 return {'auto':enabled}
@app.post('/refresh')
def refresh():
 if time.time()-monitor.get('lastBatch')[0]<65:return JSONResponse({'wait':True},429)
 feed.save('fault','')
 feed.save('manual',not monitor.get('running',True)[1])
 return {'started':True}
app.mount('/',StaticFiles(directory=root/'public',html=True))
if __name__=='__main__':
 threading.Thread(target=journal.poll,daemon=True).start()
 threading.Thread(target=monitor.main,daemon=True).start()
 uvicorn.run(app,host='127.0.0.1',port=8765,access_log=False)
