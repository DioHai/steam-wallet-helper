"""Strict product routes and local, on-demand image cache."""
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, quote
import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
import feed

router = APIRouter()
CACHE = Path(__file__).with_name('image-cache')
LOCKS = [threading.Lock() for _ in range(32)]
LIMIT = threading.BoundedSemaphore(5)
FAILURES = {}
STEAM = re.compile(r'https://community\.(?:fastly|akamai)\.steamstatic\.com/economy/image/[a-zA-Z0-9_-]+')
RAW = re.compile(r'https://raw\.githubusercontent\.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/[\w/-]+\.png')
PNG = b'\x89PNG\r\n\x1a\n'

def code(v):
    s=str(v)
    return s if re.fullmatch(r'[1-9][0-9]{0,23}',s) else ''

def metadata(item):
    links=item.get('links') or {}
    buff=re.fullmatch(r'https://buff\.163\.com/goods/([0-9]+)',links.get('buff') or '')
    youpin=urlsplit(links.get('youpin') or '')
    ids={}
    if buff:
        ids['BUFF']=code(buff[1])
    if youpin.hostname in ('youpin898.com','www.youpin898.com') and youpin.path=='/market/goods-list':
        ids['YOUPIN']=code(parse_qs(youpin.query).get('templateId',[''])[0])
    image=item.get('icon_url') or ''
    if not (STEAM.fullmatch(image) or RAW.fullmatch(image)):
        image=''
    return dict(ids=ids,image=image)

def digest(url):
    return hashlib.sha256(url.encode()).hexdigest() if url else ''

def alternate_images():
    with closing(feed.db()) as c:
        row=c.execute("SELECT t,v FROM data WHERE k='skin_images'").fetchone()
    if row and time.time()-row[0]<604800:
        return json.loads(row[1])
    try:
        r=requests.get('https://api.github.com/repos/ByMykel/CSGO-API/contents/public/api/en/skins.json',
                       headers={'Accept':'application/vnd.github.raw+json'},timeout=18,allow_redirects=False)
        if r.status_code==200:
            images={v['name']:v['image'] for v in r.json() if STEAM.fullmatch(v.get('image') or '')}
            if images:
                feed.save('skin_images',images)
                return images
    except (requests.RequestException,ValueError,TypeError,KeyError,AttributeError):
        pass
    return json.loads(row[1]) if row else {}

def store(data,watch):
    catalog={n:metadata(data[n]) for n in watch if n in data}
    if not catalog:
        return
    missing=[n for n,x in catalog.items() if not STEAM.fullmatch(x['image'])]
    if missing:
        backup=alternate_images()
        for name in missing:
            base=re.sub(r'^(StatTrak™ |Souvenir )','',name.rsplit(' (',1)[0])
            if base in backup:
                catalog[name]['image']=backup[base]
    with closing(feed.db()) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS icons(hash TEXT PRIMARY KEY,url TEXT NOT NULL)')
        # Keep prior hashes usable for pages already open during a price refresh.
        c.executemany('INSERT OR IGNORE INTO icons VALUES(?,?)',
                      [(digest(it['image']),it['image']) for it in catalog.values() if it['image']])
        for it in catalog.values():
            it['icon']=digest(it.pop('image'))
        c.execute('INSERT OR REPLACE INTO data VALUES(?,?,?)',('products',int(time.time()),json.dumps(catalog)))

def links(name,quotes,meta):
    result={}
    for platform in ('BUFF','YOUPIN','C5','HALOSKINS'):
        a=code(quotes.get(platform,{}).get('platformItemId'))
        b=code(meta.get('ids',{}).get(platform))
        if a and b and a!=b:
            continue
        i=a or b
        if not i:
            continue
        result[platform]={
            'BUFF':f'https://buff.163.com/goods/{i}',
            'YOUPIN':f'https://youpin898.com/market/goods-list?listType=30&templateId={i}&gameId=730',
            'C5':f'https://www.c5game.com/csgo/{i}/{quote(name,safe="")}/sell',
            'HALOSKINS':f'https://www.haloskins.com/market/{i}',
        }[platform]
    return result

def fetch(url):
    if STEAM.fullmatch(url):
        url+='/360fx270f'
    elif not RAW.fullmatch(url):
        raise ValueError('image origin')
    with LIMIT,requests.get(url,timeout=(4,9),stream=True,allow_redirects=False) as r:
        if r.status_code!=200:
            raise ValueError('image status')
        body=bytearray()
        for part in r.iter_content(65536):
            body.extend(part)
            if len(body)>3*1024*1024:
                raise ValueError('image size')
        if not body.startswith(PNG) or not body.endswith(b'IEND\xaeB\x60\x82'):
            raise ValueError('not a complete PNG')
        return bytes(body)

@router.get('/icons/{key}')
def icon(key:str):
    if not re.fullmatch('[0-9a-f]{64}',key):
        raise HTTPException(404)
    with LOCKS[int(key[:2],16)%len(LOCKS)]:
        path=CACHE/(key+'.png')
        if path.is_file():
            body=path.read_bytes()
        else:
            if FAILURES.get(key,0)>time.monotonic():
                raise HTTPException(503)
            with closing(sqlite3.connect(feed.DB)) as c:
                row=c.execute('SELECT url FROM icons WHERE hash=?',(key,)).fetchone()
            if not row or digest(row[0])!=key:
                raise HTTPException(404)
            try:
                body=fetch(row[0])
                CACHE.mkdir(exist_ok=True)
                temp=path.with_suffix('.tmp')
                temp.write_bytes(body)
                os.replace(temp,path)
                FAILURES.pop(key,None)
            except (requests.RequestException, ValueError, OSError):
                FAILURES[key]=time.monotonic()+300
                raise HTTPException(503)
    return Response(body,media_type='image/png',headers={'Cache-Control':'private,max-age=86400','X-Content-Type-Options':'nosniff'})
