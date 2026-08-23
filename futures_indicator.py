#!/usr/bin/env python3
"""A dependency-free futures trend/momentum indicator for OHLCV CSV data."""

from __future__ import annotations

import argparse
import csv
import math
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class Bar:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class IndicatorRow:
    bar: Bar
    ema_fast: Optional[float]
    ema_slow: Optional[float]
    rsi: Optional[float]
    atr: Optional[float]
    upper: Optional[float]
    lower: Optional[float]
    signal: str
    score: int
    stop_reference: Optional[float]


def _ema(values: list[float], period: int) -> list[Optional[float]]:
    result: list[Optional[float]] = [None] * len(values)
    if len(values) < period:
        return result
    current = sum(values[:period]) / period
    result[period - 1] = current
    alpha = 2 / (period + 1)
    for i in range(period, len(values)):
        current = values[i] * alpha + current * (1 - alpha)
        result[i] = current
    return result


def _wilder(values: list[float], period: int) -> list[Optional[float]]:
    result: list[Optional[float]] = [None] * len(values)
    if len(values) < period:
        return result
    current = sum(values[:period]) / period
    result[period - 1] = current
    for i in range(period, len(values)):
        current = (current * (period - 1) + values[i]) / period
        result[i] = current
    return result


def _rsi(closes: list[float], period: int) -> list[Optional[float]]:
    if not closes:
        return []
    gains = [0.0]
    losses = [0.0]
    for previous, current in zip(closes, closes[1:]):
        change = current - previous
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))
    avg_gains = _wilder(gains[1:], period)
    avg_losses = _wilder(losses[1:], period)
    result: list[Optional[float]] = [None]
    for gain, loss in zip(avg_gains, avg_losses):
        if gain is None or loss is None:
            result.append(None)
        elif loss == 0:
            result.append(100.0 if gain > 0 else 50.0)
        else:
            result.append(100 - 100 / (1 + gain / loss))
    return result


def _atr(bars: list[Bar], period: int) -> list[Optional[float]]:
    true_ranges: list[float] = []
    for i, bar in enumerate(bars):
        previous_close = bars[i - 1].close if i else bar.close
        true_ranges.append(
            max(bar.high - bar.low, abs(bar.high - previous_close), abs(bar.low - previous_close))
        )
    return _wilder(true_ranges, period)


def _donchian_previous(bars: list[Bar], period: int) -> tuple[list[Optional[float]], list[Optional[float]]]:
    """Return prior-period channels, avoiding look-ahead bias."""
    upper: list[Optional[float]] = [None] * len(bars)
    lower: list[Optional[float]] = [None] * len(bars)
    highs: deque[tuple[int, float]] = deque()
    lows: deque[tuple[int, float]] = deque()
    for i, bar in enumerate(bars):
        if i >= period:
            upper[i] = highs[0][1]
            lower[i] = lows[0][1]
        while highs and highs[-1][1] <= bar.high:
            highs.pop()
        while lows and lows[-1][1] >= bar.low:
            lows.pop()
        highs.append((i, bar.high))
        lows.append((i, bar.low))
        cutoff = i - period + 1
        while highs and highs[0][0] < cutoff:
            highs.popleft()
        while lows and lows[0][0] < cutoff:
            lows.popleft()
    return upper, lower


def calculate(
    bars: list[Bar], fast: int = 20, slow: int = 60, rsi_period: int = 14,
    atr_period: int = 14, channel: int = 20, atr_stop: float = 2.0,
) -> list[IndicatorRow]:
    if min(fast, slow, rsi_period, atr_period, channel) <= 0:
        raise ValueError("periods must be positive")
    if fast >= slow:
        raise ValueError("fast EMA period must be smaller than slow EMA period")
    closes = [bar.close for bar in bars]
    ema_fast = _ema(closes, fast)
    ema_slow = _ema(closes, slow)
    rsi = _rsi(closes, rsi_period)
    atr = _atr(bars, atr_period)
    upper, lower = _donchian_previous(bars, channel)
    rows: list[IndicatorRow] = []
    for i, bar in enumerate(bars):
        values = (ema_fast[i], ema_slow[i], rsi[i], atr[i], upper[i], lower[i])
        signal, score, stop = "WARMUP", 0, None
        if all(value is not None and math.isfinite(value) for value in values):
            trend = 1 if ema_fast[i] > ema_slow[i] else -1
            momentum = 1 if rsi[i] >= 55 else -1 if rsi[i] <= 45 else 0
            breakout = 1 if bar.close > upper[i] else -1 if bar.close < lower[i] else 0
            score = trend + momentum + breakout
            signal = "LONG" if score >= 2 else "SHORT" if score <= -2 else "FLAT"
            if signal == "LONG":
                stop = bar.close - atr_stop * atr[i]
            elif signal == "SHORT":
                stop = bar.close + atr_stop * atr[i]
        rows.append(IndicatorRow(bar, ema_fast[i], ema_slow[i], rsi[i], atr[i], upper[i], lower[i], signal, score, stop))
    return rows


def read_bars(path: Path) -> list[Bar]:
    bars: list[Bar] = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV has no header")
        names = {name.strip().lower(): name for name in reader.fieldnames}
        required = {"timestamp", "open", "high", "low", "close", "volume"}
        missing = required - names.keys()
        if missing:
            raise ValueError(f"CSV is missing columns: {', '.join(sorted(missing))}")
        for line_number, row in enumerate(reader, start=2):
            try:
                bar = Bar(
                    row[names["timestamp"]].strip(),
                    float(row[names["open"]]), float(row[names["high"]]),
                    float(row[names["low"]]), float(row[names["close"]]),
                    float(row[names["volume"]]),
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid number at CSV line {line_number}") from exc
            if not all(math.isfinite(x) for x in (bar.open, bar.high, bar.low, bar.close, bar.volume)):
                raise ValueError(f"non-finite number at CSV line {line_number}")
            if bar.high < max(bar.open, bar.close, bar.low) or bar.low > min(bar.open, bar.close, bar.high):
                raise ValueError(f"invalid OHLC relationship at CSV line {line_number}")
            bars.append(bar)
    return bars


def _format(value: Optional[float]) -> str:
    return "" if value is None else f"{value:.6f}"


def write_rows(rows: Iterable[IndicatorRow], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "open", "high", "low", "close", "volume", "ema_fast", "ema_slow", "rsi", "atr", "channel_upper", "channel_lower", "signal", "score", "stop_reference"])
        for row in rows:
            bar = row.bar
            writer.writerow([bar.timestamp, bar.open, bar.high, bar.low, bar.close, bar.volume, _format(row.ema_fast), _format(row.ema_slow), _format(row.rsi), _format(row.atr), _format(row.upper), _format(row.lower), row.signal, row.score, _format(row.stop_reference)])


def main() -> None:
    parser = argparse.ArgumentParser(description="Calculate a futures trend/momentum indicator from OHLCV CSV")
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("signals.csv"))
    parser.add_argument("--fast", type=int, default=20)
    parser.add_argument("--slow", type=int, default=60)
    parser.add_argument("--rsi", type=int, default=14)
    parser.add_argument("--atr", type=int, default=14)
    parser.add_argument("--channel", type=int, default=20)
    parser.add_argument("--atr-stop", type=float, default=2.0)
    args = parser.parse_args()
    rows = calculate(read_bars(args.input), args.fast, args.slow, args.rsi, args.atr, args.channel, args.atr_stop)
    write_rows(rows, args.output)
    actionable = next((row for row in reversed(rows) if row.signal != "WARMUP"), None)
    if actionable:
        print(f"latest: {actionable.bar.timestamp} {actionable.signal} score={actionable.score} stop={_format(actionable.stop_reference) or '-'}")
    print(f"wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
