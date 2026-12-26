"""USD/CNY implied Steam Community Market rate; never substitute bank FX."""
import threading
import time
import requests
import monitor
import feed

lock = threading.Lock()
retry_after = 0

def rate():
    global retry_after
    with lock:
        now = int(time.time())
        fetched, cached = monitor.get('wallet_fx', None)
        if now - fetched >= 3600 and now >= retry_after:
            retry_after = now + 300
            try:
                resp = requests.get('https://marketdb.info/api/v1/exchange-rates',
                                    timeout=7, allow_redirects=False)
                if resp.status_code == 200:
                    payload = resp.json()
                    value = float(next(r['rate'] for r in payload['rates'] if r['code']=='CNY'))
                    stamp = int(payload['timestamp']) // 1000
                    checked = int(payload['last_checked']) // 1000
                    if (payload['base']=='USD' and 1 < value < 20
                            and -300 <= now - stamp <= 4*86400
                            and -300 <= now - checked < 86400):
                        cached = dict(rate=value, stamp=stamp, checked=checked)
                        feed.save('wallet_fx',cached)
                        fetched=now
            except (requests.RequestException, ValueError, KeyError, TypeError, StopIteration):
                pass
        if cached and now-cached['stamp']<=4*86400 and now-cached['checked']<86400:
            return dict(**cached, fallback=now-fetched>=3600)
        return None
