"""Optional public translations, matched by the upstream skin ID."""
import json
import requests
from pathlib import Path
import re
import feed

def names(language):
    response = requests.get(
        f'https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/api/{language}/skins.json',
        timeout=45,
    )
    response.raise_for_status()
    return {item['id']:item['name'] for item in response.json()}

if __name__ == '__main__':
    watch = feed.read().get('watch',(0,[]))[1]
    if not watch:
        raise SystemExit('请先运行 python run.py 初始化监控名单')
    en, zh = names('en'), names('zh-CN')
    by_name = {name:zh[i] for i,name in en.items() if i in zh}
    result = {}
    for name in watch:
        base = re.sub('^(StatTrak™ |Souvenir )','',name.rsplit(' (',1)[0])
        if base in by_name:
            result[name] = by_name[base]
    if result:
        Path(__file__).with_name('names.zh.json').write_text(
            json.dumps(result, ensure_ascii=False), encoding='utf8')
    print(f'匹配 {len(result)} 个中文名称，重启服务后生效')
