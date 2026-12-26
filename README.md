# Steam Wallet Helper · 折算

本地运行的 CS2 饰品比价工具。输入目标 Steam 钱包余额，比较第三方买入成本、Steam 扣费后预计到账和持有七天的历史结果。

- **排行榜**　按买入价、成交量、波动率和报价时间筛选。默认买入价至少 1 元，可一键筛选超过 10 元的枪械皮肤。
- **七天回测**　按北京时间配对买入日与七个自然日后的收盘报价。过去 90 个卖出日缺失的数据不插值。
- **单件核价**　按需读取 Steam 最低在售和最高求购报价，按社区市场汇率折算人民币。
- **余额推荐**　给定预算目标、已有余额、单品件数上限和到账下调幅度，比较在售与求购两种方案。

不需要 Steam 登录凭证。程序不购买、不上架、不确认交易。

## 快速启动

需要 Python 3.10 或以上、Node.js 20 或以上、npm 和自己的 [SteamDT API Key](https://doc.steamdt.com/)。请在项目根目录执行以下命令。

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
npm run build
.\.venv\Scripts\python.exe -X utf8 run.py
```

### macOS 和 Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci
npm run build
.venv/bin/python -X utf8 run.py
```

程序优先读取环境变量 `STEAMDT_API_KEY`。未设置时会提示隐藏输入，密钥只在当前进程中使用。不要把密钥写进代码、截图、Issue 或 Git 提交。

打开 [本地网页](http://127.0.0.1:8765/)。首次启动会请求公开商品目录，初始化最多 1,000 件饰品。报价和日线分批到达，推荐结果会逐步出现。关闭进程即停止后台同步。

**中文搜索**　首次初始化后，可使用同一虚拟环境运行 `python translations.py` 并重启服务。该脚本下载 [ByMykel/CSGO-API](https://github.com/ByMykel/CSGO-API) 的公开中英文名称，按同一 ID 在本地匹配，无需上传监控名单。

## 数据与隐私

| 来源 | 用途 | 请求内容 |
| --- | --- | --- |
| [SteamDT](https://doc.steamdt.com/) | 多平台人民币报价、日线 | 公开饰品名、平台和周期，使用个人密钥 |
| [OpenSkin](https://openskin.dev/) | 公开目录、Steam 成交量和原币买入价 | 匿名获取全量快照 |
| [SkinPricer](https://skinpricer.com/api-docs/cs2-steam-order) | 手动核价时获取美元订单簿 | 仅所选商品的公开英文名 |
| [MarketDB](https://marketdb.info/api) | 社区市场隐含汇率 | 匿名请求汇率表 |

本地数据库为 `quotes.sqlite`。仅在回环地址提供服务，请勿直接暴露到公网。不同平台数据更新速度不同，刷新网页不会改变上游报价时间。限额、数据许可和可用性以服务商最新规定为准。

## 计算与限制

挂刀比例等于现金买入价占预计到账的百分比，越低越省。手续费按卖家实收的 5% 和 10% 分别向下取整，各至少一分。实际以 Steam 出售确认界面为准。示例：70 元买入、买家支付 115 元，预计到账 100 元，比例为 70%。

默认要求第三方报价不超过 15 分钟、Steam 报价不超过 60 分钟。订单簿核价只在当前页面生效，求购模式还会限制最高档数量。历史报价无法保证实际成交，交易保护、流动性、特殊磨损和价格变化都可能影响结果。

## 开发与测试

前端使用 Vue、TypeScript 和 ECharts，后端使用 FastAPI 与 SQLite。编辑 `app.ts` 后运行 `npm run build`，该命令同时执行组合算法测试。使用虚拟环境执行 `python -m unittest -q` 运行离线测试。启动服务并加载中文名称和行情后可运行 `npm run check` 进行联调。

## 许可

项目原创代码采用 [MIT](LICENSE) 许可。第三方依赖、商品名称、行情和服务接口分别遵循其自身许可及服务条款，MIT 许可不授予第三方数据再分发权。本项目与 Valve 无隶属关系。
