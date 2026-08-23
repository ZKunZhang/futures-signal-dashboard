# 期货趋势指标

## 直接看图表

双击打开 `index.html` 可导入 CSV。使用免 Key 在线行情时运行 `python3 server.py`，再访问 `http://127.0.0.1:8000`。

也可以直接双击启动：

- macOS：首次使用时右键打开 `启动期货看板.command`；
- Windows：双击 `启动期货看板.bat`。

启动器会寻找 Python 3、自动选择 `8000-8010` 范围内的空闲端口并打开默认浏览器。目标电脑不需要安装第三方 Python 包，但需要安装 Python 3。

在线源包括 Binance Futures 官方公开接口、Yahoo 聚合全球期货、新浪聚合国内期货，以及上期所官网公开日行情。上期所源必须填写具体合约（如 `rb2610`），不支持主连代码；国内官方实时 Level-1 行情需要授权或期货公司 CTP，不属于免 Key 数据。

页面顶部支持填写可选 API Key、切换中英文、日间/夜间主题及小/中/大三档控件尺寸。API Key 通过请求头发送给本地服务，目前用于 Binance 的 `X-MBX-APIKEY` 请求头，不会写入 URL；其他行情源继续使用公开接口。

也可以复制 `.env.example` 为本地 `.env`，配置 Binance Key：

```dotenv
BINANCE_API_KEY=your_key_here
```

`.env` 已被 Git 忽略。页面未填写 Key 时使用该本地配置；页面填写的 Key 优先。

这是一个不依赖第三方库的 Python 指标脚本。它组合四类信息：

- EMA20 / EMA60：判断中短期趋势；
- RSI14：过滤动量不足的走势，`>=55` 偏多、`<=45` 偏空；
- 唐奇安通道20：识别收盘价突破，计算时只使用前一根及更早数据，避免未来函数；
- ATR14：估算波动，并给出 2 倍 ATR 的止损参考。

三项方向评分（趋势、动量、突破）之和 `>=2` 输出 `LONG`，`<=-2` 输出 `SHORT`，否则输出 `FLAT`。数据不足时输出 `WARMUP`。

## 数据格式

准备按时间从旧到新排列、包含以下表头的 CSV：

```csv
timestamp,open,high,low,close,volume
```

## 运行

```bash
python3 futures_indicator.py market.csv -o signals.csv
```

可调整参数：

```bash
python3 futures_indicator.py market.csv -o signals.csv \
  --fast 10 --slow 30 --rsi 14 --atr 14 --channel 20 --atr-stop 2.5
```

运行测试：

```bash
python3 -m unittest -v
```

`stop_reference` 只是基于当前收盘价与 ATR 的风控参考，不含滑点、手续费、涨跌停、换月、夜盘缺口和保证金影响。正式交易前应使用目标品种、目标周期的连续合约数据做样本外回测；本项目不构成投资建议。
