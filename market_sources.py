"""Remote market-data adapters used by the local HTTP gateway."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

UA = "Mozilla/5.0 futures-signal-dashboard/1.0"


def fetch_json(url, headers=None):
    request_headers = {"User-Agent": UA, "Accept": "application/json,*/*"}
    request_headers.update(headers or {})
    with urlopen(Request(url, headers=request_headers), timeout=12) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def binance(symbol, interval, limit, api_key=""):
    if interval not in {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"}:
        raise ValueError("Binance 不支持该周期")
    headers = {"X-MBX-APIKEY": api_key} if api_key else None
    raw = fetch_json(f"https://fapi.binance.com/fapi/v1/klines?symbol={quote(symbol.upper())}&interval={interval}&limit={limit}", headers)
    return [{"timestamp":x[0], "open":float(x[1]), "high":float(x[2]), "low":float(x[3]), "close":float(x[4]), "volume":float(x[5])} for x in raw]


def yahoo(symbol, interval, range_):
    if interval not in {"5m", "15m", "30m", "60m", "1d"} or range_ not in {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y"}:
        raise ValueError("Yahoo 不支持该周期或范围")
    result = fetch_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?interval={interval}&range={range_}")["chart"]["result"][0]
    timestamps, quotes, rows = result["timestamp"], result["indicators"]["quote"][0], []
    for i, timestamp in enumerate(timestamps):
        values = [quotes.get(key, [None] * len(timestamps))[i] for key in ("open", "high", "low", "close", "volume")]
        if all(value is not None for value in values):
            rows.append({"timestamp":timestamp * 1000, "open":values[0], "high":values[1], "low":values[2], "close":values[3], "volume":values[4]})
    return rows


def sina(symbol, interval):
    minutes = {"5m":5, "15m":15, "30m":30, "60m":60}.get(interval)
    if not minutes:
        raise ValueError("新浪国内期货仅支持 5m/15m/30m/60m")
    url = "https://stock2.finance.sina.com.cn/futures/api/jsonp.php/dashboard/InnerFuturesNewService.getFewMinLine?symbol=" + quote(symbol.upper()) + f"&type={minutes}"
    with urlopen(Request(url, headers={"User-Agent":UA, "Referer":"https://finance.sina.com.cn/"}), timeout=12) as response:
        text = response.read().decode("utf-8", errors="replace")
    match = re.search(r"dashboard\((.*)\)\s*;?\s*$", text, re.S)
    if not match:
        raise ValueError("新浪返回格式异常")
    rows = []
    for item in json.loads(match.group(1)):
        try:
            rows.append({"timestamp":item.get("d"), "open":float(item["o"]), "high":float(item["h"]), "low":float(item["l"]), "close":float(item["c"]), "volume":float(item.get("v", 0))})
        except (KeyError, TypeError, ValueError):
            pass
    return rows


def shfe(symbol, days):
    symbol = symbol.lower()
    if not re.fullmatch(r"[a-z]{1,2}\d{3,4}", symbol):
        raise ValueError("上期所需要具体合约，例如 rb2610，不能使用主连 RB0")
    candidates, cursor = [], date.today()
    while len(candidates) < days * 2:
        if cursor.weekday() < 5:
            candidates.append(cursor)
        cursor -= timedelta(days=1)

    def load_day(day):
        try:
            stamp = day.strftime("%Y%m%d")
            records = fetch_json(f"https://www.shfe.com.cn/data/tradedata/future/dailydata/kx{stamp}.dat").get("o_curinstrument", [])
            def contract_id(item):
                direct = str(item.get("INSTRUMENTID", "")).strip()
                return (direct or str(item.get("PRODUCTGROUPID", "")) + str(item.get("DELIVERYMONTH", ""))).lower()
            record = next((item for item in records if contract_id(item) == symbol), None)
            if not record:
                return None
            number = lambda key: float(str(record[key]).replace(",", ""))
            return {"timestamp":f"{day.isoformat()} 15:00:00", "open":number("OPENPRICE"), "high":number("HIGHESTPRICE"), "low":number("LOWESTPRICE"), "close":number("CLOSEPRICE"), "volume":number("VOLUME")}
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        rows = [row for row in pool.map(load_day, candidates) if row]
    rows = sorted(rows, key=lambda item:item["timestamp"])[-days:]
    if not rows:
        raise ValueError("未取得上期所数据；请检查合约代码或稍后重试")
    return rows
