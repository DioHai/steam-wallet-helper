"""Start the application after installing dependencies and building the UI."""
import os
from pathlib import Path
from getpass import getpass
import runpy

ROOT = Path(__file__).resolve().parent

if __name__ == '__main__':
    os.chdir(ROOT)
    if not all((ROOT/'public'/name).is_file() for name in ['app.js','vue.js','echarts.js']):
        raise SystemExit('请先执行 npm ci 和 npm run build')
    if not os.getenv('STEAMDT_API_KEY'):
        os.environ['STEAMDT_API_KEY'] = getpass('SteamDT API Key（仅本次启动有效）: ').strip()
    if not os.getenv('STEAMDT_API_KEY'):
        raise SystemExit('未配置 SteamDT API Key')
    import feed
    if 'watch' not in feed.read():
        runpy.run_module('universe', run_name='__main__')
    runpy.run_module('server', run_name='__main__')
