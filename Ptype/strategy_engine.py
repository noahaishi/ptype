from typing import Dict, List, Tuple

def simple_moving_average(values: List[float], window: int) -> List[float]:
	if window <= 0:
		return []
	result: List[float] = []
	sum_window = 0.0
	for i, v in enumerate(values):
		sum_window += v
		if i >= window:
			sum_window -= values[i - window]
		if i >= window - 1:
			result.append(sum_window / window)
	return result

def compute_atr(klines: List[Dict], period: int = 14) -> float:
	trs: List[float] = []
	prev_close = None
	for k in klines:
		high = k['high']; low = k['low']; close = k['close']
		if prev_close is None:
			tr = high - low
		else:
			tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
		trs.append(tr)
		prev_close = close
	if len(trs) < period:
		return sum(trs) / max(len(trs), 1)
	return sum(trs[-period:]) / period

def find_support_resistance(klines: List[Dict], lookback: int = 20) -> Tuple[float, float]:
	window = klines[-lookback:] if len(klines) >= lookback else klines
	support = min(k['low'] for k in window)
	resistance = max(k['high'] for k in window)
	return support, resistance

def analyze(klines: List[Dict]) -> Dict:
	"""Return indicators and a basic signal: buy/sell/hold.
	Rules:
	- Trend (SMA): if close > SMA50 > SMA200 → uptrend; if close < SMA50 < SMA200 → downtrend
	- Volatility: ATR% = ATR(14)/close
	- Support/Resistance from last 20 candles
	- Signals:
		buy: uptrend and close near support (<1.5% above)
		sell: downtrend and close near resistance (<1.5% below)
		hold: otherwise
	"""
	closes = [k['close'] for k in klines]
	if len(closes) < 30:
		return { 'error': 'Not enough data for analysis' }
	close = closes[-1]
	sma50_list = simple_moving_average(closes, 50)
	sma200_list = simple_moving_average(closes, 200)
	sma50 = sma50_list[-1] if sma50_list else sum(closes[-50:]) / min(len(closes), 50)
	sma200 = sma200_list[-1] if sma200_list else sum(closes[-200:]) / min(len(closes), 200)
	atr = compute_atr(klines, 14)
	atr_pct = (atr / close) * 100
	support, resistance = find_support_resistance(klines, 20)

	trend = 'sideways'
	if close > sma50 > sma200:
		trend = 'up'
	elif close < sma50 < sma200:
		trend = 'down'

	# Signal generation
	signal = 'hold'
	near_support = (close - support) / close * 100 <= 1.5
	near_resistance = (resistance - close) / close * 100 <= 1.5
	if trend == 'up' and near_support:
		signal = 'buy'
	elif trend == 'down' and near_resistance:
		signal = 'sell'

	return {
		'close': close,
		'sma50': sma50,
		'sma200': sma200,
		'trend': trend,
		'atr': atr,
		'atr_pct': atr_pct,
		'support': support,
		'resistance': resistance,
		'signal': signal
	}


