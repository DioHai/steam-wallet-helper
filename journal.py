"""Private local ledger and edge-triggered reminders. No outbound requests."""
from contextlib import closing
from pathlib import Path
import json
import os
import sqlite3
import subprocess
import time
import uuid
import logging
from fastapi import APIRouter, HTTPException, Request
import monitor
import ranking

DB = Path(__file__).with_name('journal.sqlite')
router = APIRouter()
log = logging.getLogger(__name__)

def change(fn):
    with closing(sqlite3.connect(DB, timeout=10)) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS journal(id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT payload FROM journal WHERE id=1").fetchone()
        state = json.loads(row[0]) if row else dict(trades=[], alerts=[], events=[], desktop=False)
        result = fn(state)
        payload = json.dumps(state, ensure_ascii=False)
        if not row or payload != row[0]:
            con.execute("INSERT OR REPLACE INTO journal VALUES (1, ?)", (payload,))
        return result

def require(condition, message):
    if not condition:
        raise HTTPException(400, message)

def number(obj, field, minimum=1, maximum=100000000):
    v = obj.get(field)
    require(type(v) is int and minimum <= v <= maximum, '请检查金额、数量或时间')
    return v

def find(items, key):
    item = next((x for x in items if x['id']==key), None)
    require(item is not None, '记录已变更，请刷新后重试')
    return item

def apply(state, cmd, now, names):
    op = cmd.get('op')
    key = cmd.get('id')
    if op == 'read':
        for e in state['events']:
            if e['id'] in cmd.get('ids', []):
                e['read'] = True
    elif op == 'desktop':
        state['desktop'] = cmd.get('value') is True and os.name == 'nt'
    elif op in ('deleteTrade','deleteAlert','toggle'):
        items = state['trades' if op=='deleteTrade' else 'alerts']
        item = find(items, key)
        if op=='toggle':
            item.update(enabled=not item['enabled'], hit=False)
        else:
            items.remove(item)
    elif op in ('trade','alert'):
        name = cmd.get('name')
        trades = op=='trade'
        items = state['trades' if trades else 'alerts']
        item = find(items,key) if key else dict(id=uuid.uuid4().hex)
        require(name in names or (key and name==item['name']), '请选择监控中的饰品')
        if trades:
            qty = number(cmd,'qty',1,100000)
            unit = number(cmd,'unit')
            bought = number(cmd,'bought',1,now+60)
            unlock = number(cmd,'unlock',bought,4102444800)
            platform = cmd.get('platform')
            require(isinstance(platform,str) and 0<len(platform)<=40, '请输入购买平台')
            sales = item.get('sales',[])
            require(qty>=sum(x['qty'] for x in sales), '购买量不能少于已售件数')
            require(not sales or (name==item['name'] and unlock<=min(x['time'] for x in sales)), '已售批次不能更换饰品，解锁时间不能晚于首次卖出')
            notified = item.get('notified',False) and item.get('unlock')==unlock
            item.update(name=name, qty=qty,unit=unit,platform=platform,bought=bought,
                        unlock=unlock,notified=notified,sales=sales)
        else:
            metric=cmd.get('metric')
            require(metric in ('cost','ratio','steam'),'未知提醒类型')
            value=number(cmd,'value')
            require(not any(x['id']!=key and (x['name'],x['metric'],x['value'])==(name,metric,value) for x in items),'已有相同提醒')
            item.update(name=name,metric=metric,value=value,enabled=True,hit=False)
        if not key:
            items.insert(0,item)
    elif op in ('sell','undoSale'):
        t=find(state['trades'],key)
        sales=t['sales']
        if op=='sell':
            qty=number(cmd,'qty',1,t['qty']-sum(x['qty'] for x in sales))
            amount=number(cmd,'amount',1,10**12)
            require(now>=t['unlock'],'尚未到解锁时间，请先核对库存时间')
            sold=number(cmd,'time',t['unlock'],now+60)
            sales.append(dict(qty=qty,amount=amount,time=sold))
        else:
            require(sales and sales[-1]==cmd.get('sale'),'卖出记录已变化')
            sales.pop()
    else:
        raise HTTPException(400,'未知操作')

def reading(row, metric, now):
    if not row:
        return None
    def fresh(key,limit):
        return 0<=now-(row[key].get('updateTime') or 0)<=limit
    if metric=='steam':
        return round(row['steam']['sellPrice']*100) if fresh('steam',3600) else None
    if not fresh('buy',900):
        return None
    if metric=='cost':
        return row['cost']
    if fresh('steam',3600) and row['net']>0:
        return row['cost']*10000/row['net']
    return None

def evaluate(state, rows, now):
    added=[]
    def emit(name, text, kind):
        added.append(dict(id=uuid.uuid4().hex,time=now,name=name,text=text,kind=kind,read=False))
    for t in state['trades']:
        remaining=t['qty']-sum(x['qty'] for x in t['sales'])
        if remaining and now>=t['unlock'] and not t['notified']:
            t['notified']=True
            emit(t['name'],f'{remaining} 件已到预计解锁时间，请核对 Steam 库存','unlock')
    for a in state['alerts']:
        if not a['enabled']:
            continue
        row=rows.get(a['name'])
        key=a['metric']
        v=reading(row,key,now)
        if v is None:
            continue
        hit=v>=a['value'] if key=='steam' else v<=a['value']
        if hit and not a['hit']:
            title={'cost':'买入价','ratio':'挂刀比例','steam':'Steam 在售价'}[key]
            fmt=lambda n:f'{n/100:.2f}%' if key=='ratio' else f'¥{n/100:.2f}'
            sign='≥' if key=='steam' else '≤'
            source='SteamDT' if key=='steam' else row['buy']['platform']
            emit(a['name'],f"{source} · {title} {fmt(v)} {sign} {fmt(a['value'])}",'price')
        a['hit']=hit
    state['events']=(added+state['events'])[:200]
    return added

def notify(events):
    if os.name!='nt' or not events:
        return
    script="""Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $n=New-Object System.Windows.Forms.NotifyIcon
    $n.Icon=[System.Drawing.SystemIcons]::Information
    $n.Visible=$true
    $n.ShowBalloonTip(7000,'Steam Wallet Helper',$env:WALLET_NOTICE,[System.Windows.Forms.ToolTipIcon]::Info)
    Start-Sleep -Seconds 9
    $n.Dispose()"""
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','TEMP','TMP','PATH','USERPROFILE','APPDATA','LOCALAPPDATA')}
    env['WALLET_NOTICE']=(events[0]['name']+' · '+events[0]['text'] if len(events)==1 else f'有 {len(events)} 条新提醒，打开本地助手查看')
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    subprocess.Popen([str(exe),'-NoProfile','-NonInteractive','-WindowStyle','Hidden','-Command',script],
                     env=env,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def prices(names):
    quotes=monitor.get('quotes',{})[1]
    extra=monitor.get('open',{})[1]
    result={}
    for name in names:
        q=quotes.get(name,{})
        steam=q.get('STEAM',{})
        offers=monitor.choose(q,extra.get(name,[0,0,{}])[2],time.time())
        result[name]=dict(steam=steam,buy=offers[0] if offers else {},
                          net=ranking.net(steam.get('sellPrice') or 0),
                          cost=round(offers[0]['sellPrice']*100) if offers else 0)
    return result

def poll():
    while True:
        try:
            alerts,trades=change(lambda s:({x['name'] for x in s['alerts'] if x['enabled']},any(not t['notified'] for t in s['trades'])))
            if alerts or trades:
                try:
                    rows=prices(alerts) if alerts else {}
                except Exception as exc:
                    log.warning('Quote check unavailable: %s',type(exc).__name__)
                    rows={}
                events,desktop=change(lambda s:(evaluate(s,rows,int(time.time())),s['desktop']))
                if desktop:
                    notify(events)
        except Exception as exc:
            log.warning('Local reminder check failed: %s',type(exc).__name__)
        time.sleep(15)

@router.get('/journal')
def view():
    return change(lambda s:s)

@router.post('/journal')
def post(cmd:dict, request:Request):
    require(request.headers.get('content-type','').split(';')[0]=='application/json','请使用 JSON')
    names=monitor.get('watch',[])[1]
    def mutate(s):
        apply(s,cmd,int(time.time()),names)
        return s
    return change(mutate)
