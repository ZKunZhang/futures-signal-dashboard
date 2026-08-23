function ema(values, period) {
  const result = Array(values.length).fill(null);
  if (values.length < period) return result;
  let current = values.slice(0, period).reduce((sum, value) => sum + value, 0) / period;
  result[period - 1] = current;
  const alpha = 2 / (period + 1);
  for (let i = period; i < values.length; i++) result[i] = current = values[i] * alpha + current * (1 - alpha);
  return result;
}

function wilder(values, period) {
  const result = Array(values.length).fill(null);
  if (values.length < period) return result;
  let current = values.slice(0, period).reduce((sum, value) => sum + value, 0) / period;
  result[period - 1] = current;
  for (let i = period; i < values.length; i++) result[i] = current = (current * (period - 1) + values[i]) / period;
  return result;
}

function rsi(closes, period) {
  const gains = [], losses = [];
  for (let i = 1; i < closes.length; i++) {
    const change = closes[i] - closes[i - 1];
    gains.push(Math.max(0, change)); losses.push(Math.max(0, -change));
  }
  const averageGains = wilder(gains, period), averageLosses = wilder(losses, period), result = [null];
  for (let i = 0; i < averageGains.length; i++) result.push(averageGains[i] == null ? null : averageLosses[i] === 0 ? (averageGains[i] > 0 ? 100 : 50) : 100 - 100 / (1 + averageGains[i] / averageLosses[i]));
  return result;
}

export function calculateIndicators(bars, options) {
  const {fast, slow, rsiPeriod, atrPeriod, channel, atrStop} = options;
  if (fast >= slow) throw new Error('PERIOD_ORDER');
  const closes = bars.map(bar => bar.close), fastEma = ema(closes, fast), slowEma = ema(closes, slow), rsiValues = rsi(closes, rsiPeriod);
  const trueRanges = bars.map((bar, i) => Math.max(bar.high - bar.low, Math.abs(bar.high - (bars[i - 1]?.close ?? bar.close)), Math.abs(bar.low - (bars[i - 1]?.close ?? bar.close))));
  const atrValues = wilder(trueRanges, atrPeriod);
  return bars.map((bar, i) => {
    let upper = null, lower = null;
    if (i >= channel) { const previous = bars.slice(i - channel, i); upper = Math.max(...previous.map(x => x.high)); lower = Math.min(...previous.map(x => x.low)); }
    let signal = 'WARMUP', score = 0, stop = null;
    if ([fastEma[i], slowEma[i], rsiValues[i], atrValues[i], upper, lower].every(Number.isFinite)) {
      score = (fastEma[i] > slowEma[i] ? 1 : -1) + (rsiValues[i] >= 55 ? 1 : rsiValues[i] <= 45 ? -1 : 0) + (bar.close > upper ? 1 : bar.close < lower ? -1 : 0);
      signal = score >= 2 ? 'LONG' : score <= -2 ? 'SHORT' : 'FLAT';
      stop = signal === 'LONG' ? bar.close - atrStop * atrValues[i] : signal === 'SHORT' ? bar.close + atrStop * atrValues[i] : null;
    }
    return {...bar, ef:fastEma[i], es:slowEma[i], rsi:rsiValues[i], atr:atrValues[i], upper, lower, score, signal, stop};
  });
}
