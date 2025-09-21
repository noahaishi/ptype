from typing import Dict, List, Tuple
from math import sqrt
from strategy_engine import analyze

def simulate_trades(klines: List[Dict], risk_per_trade: float = 0.01) -> Dict:
	"""Paper backtest using strategy_engine.analyze on rolling windows.
	Rules:
	- On each candle, compute analysis on history up to that candle and produce signal.
	- Enter next candle open if signal is buy/sell; exit on opposite signal or stop.
	- Stop distance = 1.5 * ATR; position size based on risk_per_trade and stop distance.
	- No leverage; base currency PnL.
	"""
	balance = 1.0  # start equity
	peak_equity = 1.0
	max_drawdown = 0.0
	trades: List[Dict] = []
	position = None  # {side, entry, size, stop}

	cl = klines
	for i in range(60, len(cl) - 1):
		history = cl[:i]
		curr = cl[i]
		next_open = cl[i+1]['open']
		res = analyze(history)
		if 'error' in res:
			continue

		# Update open position stop/exit
		if position is not None:
			# stop check on current low/high
			stopped = False
			if position['side'] == 'long' and curr['low'] <= position['stop']:
				pnl = (position['stop'] - position['entry']) * position['size']
				balance += pnl
				trades.append({ 'exit_reason': 'stop', **position, 'exit': position['stop'], 'pnl': pnl })
				position = None
				stopped = True
			elif position['side'] == 'short' and curr['high'] >= position['stop']:
				pnl = (position['entry'] - position['stop']) * position['size']
				balance += pnl
				trades.append({ 'exit_reason': 'stop', **position, 'exit': position['stop'], 'pnl': pnl })
				position = None
				stopped = True

			# reverse on signal
			if not stopped and ((position and position['side']=='long' and res['signal']=='sell') or (position and position['side']=='short' and res['signal']=='buy')):
				exit_price = next_open
				pnl = (exit_price - position['entry']) * position['size'] if position['side']=='long' else (position['entry'] - exit_price) * position['size']
				balance += pnl
				trades.append({ 'exit_reason': 'signal', **position, 'exit': exit_price, 'pnl': pnl })
				position = None

		# Enter on signals if flat
		if position is None and res['signal'] in ('buy','sell'):
			atr = max(res['atr'], 1e-8)
			stop_dist = 1.5 * atr
			# Position size from risk per trade
			risk_amount = balance * risk_per_trade
			size = risk_amount / stop_dist
			if res['signal'] == 'buy':
				position = { 'side': 'long', 'entry': next_open, 'size': size, 'stop': next_open - stop_dist }
			else:
				position = { 'side': 'short', 'entry': next_open, 'size': size, 'stop': next_open + stop_dist }

		# Track drawdown
		peak_equity = max(peak_equity, balance)
		max_drawdown = max(max_drawdown, (peak_equity - balance) / peak_equity)

	# Close open position at last close
	if position is not None:
		last_close = cl[-1]['close']
		pnl = (last_close - position['entry']) * position['size'] if position['side']=='long' else (position['entry'] - last_close) * position['size']
		balance += pnl
		trades.append({ 'exit_reason': 'end', **position, 'exit': last_close, 'pnl': pnl })

	# Metrics
	profits = [t['pnl'] for t in trades]
	wins = [p for p in profits if p > 0]
	loses = [p for p in profits if p <= 0]
	win_rate = (len(twins) / len(profits)) * 100 if profits else 0.0
	profit_factor = (sum(twins) / abs(sum(loses))) if loses and sum(loses) != 0 else (float('inf') if sum(twins) > 0 else 0.0)

	# Daily-ish returns from candle to candle using balance changes (approx)
	# For a rough Sharpe, compute mean/std of trade returns
	returns = []
	prev_eq = 1.0
	for t in trades:
		prev_balance = prev_eq
		prev_eq += t['pnl']
		if prev_balance != 0:
			returns.append(t['pnl'] / prev_balance)
	if returns:
		m = sum(returns) / len(returns)
		var = sum((r - m) ** 2 for r in returns) / max((len(returns) - 1), 1)
		std = sqrt(max(var, 1e-12))
		sharpe = (m / std) * sqrt(252) if std > 0 else 0.0
	else:
		sharpe = 0.0

	return {
		'final_equity': balance,
		'trades': trades,
		'metrics': {
			'win_rate_pct': win_rate,
			'profit_factor': profit_factor,
			'sharpe': sharpe,
			'max_drawdown_pct': max_drawdown * 100
		}
	}


