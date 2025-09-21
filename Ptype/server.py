from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import requests
from openai_client import OpenAIClient
from config import Config
from binance_client import BinanceClient
from strategy_engine import analyze
from backtester import simulate_trades
from journal import append_entry, read_entries
from coingecko_client import CoinGeckoClient
from moralis_client import MoralisClient
import threading
import time

app = Flask(__name__)
CORS(app)

openai_client = None
binance = None
coingecko = None
moralis = None
# Optional Gemini client
try:
	from gemini_client import GeminiClient
	gemini_client = None
except Exception:
	GeminiClient = None
	gemini_client = None

try:
	# Initialize only if key exists
	if os.getenv('OPENAI_API_KEY'):
		openai_client = OpenAIClient()
	if os.getenv('GEMINI_API_KEY') and GeminiClient is not None:
		try:
			gemini_client = GeminiClient()
		except Exception:
			gemini_client = None
except Exception:
	openai_client = None
	gemini_client = None

# Always init Binance client for market data
try:
	binance = BinanceClient()
	print("Binance client initialized successfully")
except Exception as e:
	print(f"Failed to initialize Binance client: {e}")
	binance = None
try:
	coingecko = CoinGeckoClient()
	print("CoinGecko client initialized successfully")
except Exception as e:
	print(f"Failed to initialize CoinGecko client: {e}")
	coingecko = None
try:
	moralis = MoralisClient()
except Exception:
	moralis = None

def _normalize_symbol(text: str) -> str:
	"""Convert free-text like 'btc' or 'btc/usdt' to a Binance symbol e.g. BTCUSDT."""
	t = (text or '').upper().replace('-', '').replace('/', '')
	if t.endswith('USDT') and len(t) >= 7:
		return t
	aliases = {
		'BTC': 'BTCUSDT', 'ETH': 'ETHUSDT', 'BNB': 'BNBUSDT', 'SOL': 'SOLUSDT', 'XRP': 'XRPUSDT',
		'DOGE': 'DOGEUSDT', 'ADA': 'ADAUSDT', 'MATIC': 'MATICUSDT', 'ARB': 'ARBUSDT', 'OP': 'OPUSDT',
		'AVAX': 'AVAXUSDT', 'AVA': 'AVAXUSDT', 'LINK': 'LINKUSDT', 'DOT': 'DOTUSDT', 'TRX': 'TRXUSDT', 'ATOM': 'ATOMUSDT',
		'LTC': 'LTCUSDT', 'PEPE': 'PEPEUSDT', 'SHIB': 'SHIBUSDT'
	}
	return aliases.get(t, f"{t}USDT")

def _extract_symbol_from_text(user_message: str) -> str:
	import re
	text = (user_message or '').lower()
	
	# First, try to extract explicit symbol patterns (XYZ/USDT, XYZ-USDT, etc.)
	explicit_patterns = [
		r'\b([a-z]{2,10})\s*[/-]\s*usdt\b',  # XYZ/USDT or XYZ-USDT
		r'\b([a-z]{2,10})usdt\b',            # XYZUSDT
		r'\b([a-z]{2,10})\s*usdt\b'          # XYZ USDT
	]
	
	for pattern in explicit_patterns:
		m = re.search(pattern, text)
		if m:
			candidate = _normalize_symbol(m.group(1).upper())
			if _validate_symbol_exists(candidate):
				return candidate
	
	# Tokenize on non-letters
	tokens = re.findall(r"[a-z]{2,12}", text)
	if not tokens:
		return ''
	
	# Common stopwords we should ignore
	stop = {
		'what','whats','the','latest','price','current','recent','please','pls','of','a','an','is','for','and','coin','token','how','much',
		'market','cap','mkt','liquidity','volume','vol','value','worth','change','percent','pct','high','low','24h','24','hour',
		'chart','candlestick','ohlc','historical','history','candle','graph','show','me','char','should','buy','sell','hold',
		'good','bad','investment','now','recommend','recommendation','analysis','trend','sentiment'
	}
	
	# Enhanced known symbols with more comprehensive coverage
	known = {
		'btc','bitcoin','eth','ethereum','bnb','sol','solana','xrp','doge','dogecoin','ada','cardano','matic','polygon',
		'arb','arbitrum','op','optimism','avax','avalanche','ava','link','chainlink','dot','polkadot','trx','tron',
		'atom','cosmos','ltc','litecoin','pepe','shib','shiba','uni','uniswap','aave','comp','compound','sushi',
		'crv','curve','1inch','yfi','yearn','bal','balancer','snx','synthetix','mkr','maker','usdc','usdt','busd',
		'wbtc','weth','steth','ldo','lido','frax','lusd','dai','tusd','gusd','usdp','usdd','tether','usd','dollar'
	}
	
	# Alias mapping for common names
	alias_map = {
		'bitcoin':'btc','ethereum':'eth','solana':'sol','cardano':'ada','polygon':'matic','arbitrum':'arb',
		'optimism':'op','avalanche':'avax','chainlink':'link','polkadot':'dot','tron':'trx','cosmos':'atom',
		'litecoin':'ltc','dogecoin':'doge','shiba':'shib','uniswap':'uni','compound':'comp','curve':'crv',
		'yearn':'yfi','balancer':'bal','synthetix':'snx','maker':'mkr'
	}
	
	# Try each token in order of appearance
	for tok in tokens:
		if tok in stop:
			continue
			
		# Check if it's a known symbol
		if tok in known:
			base = alias_map.get(tok, tok).upper()
			candidate = _normalize_symbol(base)
			if _validate_symbol_exists(candidate):
				return candidate
		
		# Try direct symbol validation for unknown tokens
		candidate = _normalize_symbol(tok.upper())
		if _validate_symbol_exists(candidate):
			return candidate
		
		# Try searching for partial matches in Binance
		if binance and len(tok) >= 3:
			matches = binance.search_symbols(tok, limit=5)
			if matches:
				# Prefer USDT pairs
				for match in matches:
					if match['quoteAsset'] == 'USDT':
						return match['symbol']
				# Fallback to first match
				return matches[0]['symbol']
	
	return ''

def _validate_symbol_exists(symbol: str) -> bool:
	"""Check if a symbol exists on any available exchange"""
	if not symbol:
		return False
	
	# Try Binance first (most comprehensive)
	if binance:
		try:
			if binance.validate_symbol(symbol):
				return True
		except Exception:
			pass
	
	# Try Moralis for ERC-20 tokens
	if moralis:
		try:
			# Check if it's a known token in our mapping
			base_symbol = symbol.replace('USDT', '')
			if moralis.map_symbol(symbol):
				return True
		except Exception:
			pass
	
	return False

def try_market_query(user_message: str):
	"""If the message asks for market data, fetch via Binance and return a tailored reply or None."""
	if not binance:
		return None
	text = (user_message or '').lower()
	symbol = _extract_symbol_from_text(text)
	if not symbol:
		return None

	# Detect requested metrics - be more specific about market cap
	wants_price = any(k in text for k in ['price', 'last', 'quote']) and not any(k in text for k in ['market cap', 'mkt cap', 'marketcap'])
	wants_market_cap = any(k in text for k in ['market cap', 'mkt cap', 'marketcap', 'cap'])
	wants_change_pct = any(k in text for k in ['percent', 'pct', '%']) or '24h change%' in text
	wants_change_abs = 'change' in text and not wants_change_pct
	wants_high = 'high' in text
	wants_low = 'low' in text
	wants_volume = any(k in text for k in ['volume', 'vol', 'liquidity'])

	# If asking for market cap specifically, don't fall back to price
	if wants_market_cap:
		# Try CoinGecko first for market cap data
		try:
			if coingecko:
				cg_data = coingecko.get_market_info(symbol)
				if cg_data and cg_data.get('market_cap'):
					cap = cg_data['market_cap']
					cap_str = f"${cap/1e9:.2f}B" if cap >= 1e9 else f"${cap/1e6:.2f}M" if cap >= 1e6 else f"${cap:,.0f}"
					parts = [f"Market Cap: {cap_str}"]
					
					# Add price if available
					if cg_data.get('price'):
						parts.insert(0, f"Price: ${cg_data['price']:,.6f}")
					
					# Add 24h change if available
					if cg_data.get('price_change_percentage_24h') is not None:
						parts.append(f"24h: {cg_data['price_change_percentage_24h']:+.2f}%")
					
					# Add supply info if available
					if cg_data.get('circulating_supply'):
						parts.append(f"Circ: {cg_data['circulating_supply']:,.0f}")
					
					return f"{symbol} — {' | '.join(parts)}"
		except Exception as e:
			print(f"CoinGecko market cap error: {e}")
			pass
		
		# Fallback: Use Binance price + estimated supply for major coins
		try:
			if binance:
				price_info = binance.get_24h_change(symbol)
				if price_info and price_info.get('price'):
					price = price_info['price']
					# Known circulating supplies for major coins (approximate)
					supply_estimates = {
						'BTCUSDT': 19_800_000,  # ~19.8M BTC
						'ETHUSDT': 120_000_000,  # ~120M ETH
						'BNBUSDT': 150_000_000,  # ~150M BNB
						'SOLUSDT': 450_000_000,  # ~450M SOL
						'XRPUSDT': 55_000_000_000,  # ~55B XRP
						'DOGEUSDT': 140_000_000_000,  # ~140B DOGE
						'ADAUSDT': 35_000_000_000,  # ~35B ADA
						'MATICUSDT': 9_000_000_000,  # ~9B MATIC
						'AVAXUSDT': 360_000_000,  # ~360M AVAX
						'LINKUSDT': 1_000_000_000,  # ~1B LINK
						'DOTUSDT': 1_200_000_000,  # ~1.2B DOT
						'LTCUSDT': 74_000_000,  # ~74M LTC
					}
					
					base_symbol = symbol.replace('USDT', '')
					estimated_supply = supply_estimates.get(symbol)
					
					if estimated_supply:
						estimated_cap = price * estimated_supply
						cap_str = f"${estimated_cap/1e9:.2f}B" if estimated_cap >= 1e9 else f"${estimated_cap/1e6:.2f}M" if estimated_cap >= 1e6 else f"${estimated_cap:,.0f}"
						parts = [f"Price: ${price:,.6f}", f"Est. Market Cap: {cap_str}"]
						
						if price_info.get('change_percent') is not None:
							parts.append(f"24h: {price_info['change_percent']:+.2f}%")
						
						parts.append(f"Est. Supply: {estimated_supply:,.0f}")
						parts.append("(Note: Estimated values)")
						
						return f"{symbol} — {' | '.join(parts)}"
					else:
						# For unknown coins, just show price
						parts = [f"Price: ${price:,.6f}"]
						if price_info.get('change_percent') is not None:
							parts.append(f"24h: {price_info['change_percent']:+.2f}%")
						parts.append("Market cap data unavailable")
						return f"{symbol} — {' | '.join(parts)}"
		except Exception as e:
			print(f"Binance fallback error: {e}")
			pass
		
		# If all else fails, return None to fall through to other handlers
		return None

	# If none specified, default to price summary
	specific = any([wants_price, wants_change_pct, wants_change_abs, wants_high, wants_low, wants_volume])

	info = binance.get_24h_change(symbol)
	if not info:
		p = binance.get_current_price(symbol)
		if p is None:
			return None
		# Only price available
		return f"{symbol} price: ${p:,.6f}"

	parts = []
	label = info['symbol']
	if not specific or wants_price:
		parts.append(f"${info['price']:,.6f}")
	if wants_change_pct:
		parts.append(f"24h {info['change_percent']:.2f}%")
	if wants_change_abs:
		parts.append(f"24h ${info['change']:,.6f}")
	if wants_high:
		parts.append(f"High ${info['high']:,.6f}")
	if wants_low:
		parts.append(f"Low ${info['low']:,.6f}")
	if wants_volume:
		parts.append(f"Volume {info['volume']:,.0f}")

	if not parts:
		parts = [f"${info['price']:,.6f}", f"24h {info['change_percent']:.2f}%"]
	return f"{label}: " + " | ".join(parts)

@app.route('/chat', methods=['POST'])
def chat():
	data = request.get_json(silent=True) or {}
	user_message = (data.get('message') or '').strip()
	# Optional short conversation history: list of { role, content }
	history = data.get('history') if isinstance(data.get('history'), list) else None
	if not user_message:
		return jsonify({ 'error': 'Missing message' }), 400

	# Build a minimal data payload compatible with OpenAIClient.generate_insight
	payload = {
		'timestamp': data.get('timestamp'),
		'recent_events': data.get('recent_events') or [],
		'price_data': data.get('price_data') or {},
		'reddit_data': data.get('reddit_data') or {},
		'twitter_data': data.get('twitter_data') or {},
	}

	# Use the "user_message" as the specific analysis request by injecting it
	# The OpenAIClient expects a structured prompt, so we add it as an event
	payload['recent_events'] = payload.get('recent_events', []) + [f"User asks: {user_message}"]

	# If user explicitly asks buy/sell/hold for a specific coin, run a fast
	# deterministic technical analysis instead of generic market summary.
	text_lower = user_message.lower()
	symbol_for_intent = _extract_symbol_from_text(text_lower)
	# Clarify if user asks an actionable question without specifying a coin
	action_words = any(w in text_lower for w in [
		"should i buy","should i sell","buy or sell","sell or buy","should i hold","hold or sell",
		"price","worth","value","volume","mkt cap","market cap","liquidity","news","trend","sentiment",
		"rsi","macd","oversold","overbought","indicator","ta","technical","chart","candlestick","ohlc",
		"historical","price history","candle","graph","chart"
	])
	if not symbol_for_intent and action_words:
		return jsonify({ 'reply': "What coin do you mean my guy" })
	intent_words = any(w in text_lower for w in [
		"should i buy","should i sell","buy or sell","sell or buy","should i hold","hold or sell"
	])
	if symbol_for_intent and intent_words and binance is not None:
		kl = binance.get_klines(symbol_for_intent, interval='1h', limit=240)
		if kl and len(kl) >= 60:
			res = analyze(kl)
			if 'error' not in res:
				atr_level = 'low' if res['atr_pct'] < 1 else ('moderate' if res['atr_pct'] < 2 else 'high')
				context = []
				context.append(f"Trend: {res['trend']} (SMA50 {res['sma50']:.4f} vs SMA200 {res['sma200']:.4f})")
				context.append(f"Volatility: {res['atr_pct']:.2f}% ATR ({atr_level})")
				context.append(f"Support/Resistance: {res['support']:.4f} / {res['resistance']:.4f}")
				rec = res['signal'].upper()
				lines = [f"{symbol_for_intent} — Recommendation: {rec}"]
				lines.extend(context)
				# Short actionable advice
				if res['signal'] == 'buy':
					lines.append(f"Consider entries near support (~{res['support']:.4f}); use layered buys")
					lines.append("Use a stop slightly below support and size per volatility")
				elif res['signal'] == 'sell':
					lines.append(f"Consider trimming near resistance (~{res['resistance']:.4f})")
					lines.append("Avoid fighting strong trends; respect stops")
				else:
					lines.append("Hold: wait for clearer trend or retest of key levels")
				try:
					quote = (openai_client.signature_quote if openai_client else "Never get too greedy, the moment you do that you've lost your advantage. - Avi")
				except Exception:
					quote = "Never get too greedy, the moment you do that you've lost your advantage. - Avi"
				return jsonify({ 'reply': "\n".join(lines) + f"\n\n{quote}" })

	# Handle chart/OHLC queries first (before market query)
	chart_keywords = ['chart', 'candlestick', 'ohlc', 'historical', 'price history', 'candle', 'graph', 'char']
	has_chart_keyword = any(k in text_lower for k in chart_keywords)
	if has_chart_keyword and symbol_for_intent:
		try:
			# Extract interval and days from the message
			interval = '1d'  # default
			days = 30  # default
			
			# Detect interval keywords
			if any(k in text_lower for k in ['minute', '1m', '5m', '15m']):
				interval = '1h' if 'hour' in text_lower else '1d'
			elif any(k in text_lower for k in ['hour', '1h', '4h']):
				interval = '1h'
			elif any(k in text_lower for k in ['day', 'daily', '1d']):
				interval = '1d'
			
			# Detect time period
			if any(k in text_lower for k in ['week', '7 days']):
				days = 7
			elif any(k in text_lower for k in ['month', '30 days']):
				days = 30
			elif any(k in text_lower for k in ['3 months', '90 days']):
				days = 90
			elif any(k in text_lower for k in ['year', '365 days']):
				days = 365
			
			# Get chart data directly (no HTTP request)
			chart_data = None
			source = 'unknown'
			
			# Try Moralis first for OHLC data
			try:
				if moralis:
					ohlc_data = moralis.get_ohlcv(symbol_for_intent, interval, days)
					if ohlc_data and ohlc_data.get('data'):
						chart_data = ohlc_data['data']
						source = 'moralis'
			except Exception as e:
				print(f"Error fetching OHLC data from Moralis: {e}")
			
			# Fallback to Binance for basic historical data
			if not chart_data and binance:
				try:
					# Map interval to Binance format
					binance_interval_map = {
						'1m': '1m', '5m': '5m', '15m': '15m',
						'1h': '1h', '4h': '4h', '1d': '1d'
					}
					binance_interval = binance_interval_map.get(interval, '1d')
					
					# Calculate limit based on days and interval
					limits = {
						'1m': min(days * 24 * 60, 1000),
						'5m': min(days * 24 * 12, 1000),
						'15m': min(days * 24 * 4, 1000),
						'1h': min(days * 24, 1000),
						'4h': min(days * 6, 1000),
						'1d': min(days, 1000)
					}
					limit = limits.get(interval, 1000)
					
					klines = binance.get_klines(symbol_for_intent, interval=binance_interval, limit=limit)
					if klines:
						chart_data = []
						for kline in klines:
							chart_data.append({
								'timestamp': kline[0],
								'open': float(kline[1]),
								'high': float(kline[2]),
								'low': float(kline[3]),
								'close': float(kline[4]),
								'volume': float(kline[5])
							})
						source = 'binance'
				except Exception as e:
					print(f"Error fetching historical data from Binance: {e}")
			
			if chart_data:
				count = len(chart_data)
				
				# Get latest and oldest prices for summary
				latest = chart_data[-1] if chart_data else {}
				oldest = chart_data[0] if chart_data else {}
				
				# Calculate price change
				price_change = 0
				price_change_pct = 0
				if latest.get('close') and oldest.get('close'):
					price_change = latest['close'] - oldest['close']
					price_change_pct = (price_change / oldest['close']) * 100
				
				# Format response
				parts = [f"📊 {symbol_for_intent} Chart ({interval}, {days} days)"]
				parts.append(f"Data points: {count} ({source})")
				if latest.get('close'):
					parts.append(f"Latest: ${latest['close']:,.6f}")
				if price_change != 0:
					change_str = f"{price_change:+.6f}" if abs(price_change) < 1 else f"{price_change:+,.2f}"
					pct_str = f"{price_change_pct:+.2f}%"
					parts.append(f"Period change: {change_str} ({pct_str})")
				
				# Add OHLC summary for latest candle
				if latest.get('open') and latest.get('high') and latest.get('low') and latest.get('close'):
					parts.append(f"Latest OHLC: O${latest['open']:.6f} H${latest['high']:.6f} L${latest['low']:.6f} C${latest['close']:.6f}")
				
				reply = " | ".join(parts)
				try:
					quote = (openai_client.signature_quote if openai_client else "Never get too greedy, the moment you do that you've lost your advantage. - Avi")
				except Exception:
					quote = "Never get too greedy, the moment you do that you've lost your advantage. - Avi"
				return jsonify({ 'reply': f"{reply}\n\n{quote}" })
			else:
				# No chart data available
				reply = f"📊 {symbol_for_intent} Chart data not available for {interval} interval"
				try:
					quote = (openai_client.signature_quote if openai_client else "Never get too greedy, the moment you do that you've lost your advantage. - Avi")
				except Exception:
					quote = "Never get too greedy, the moment you do that you've lost your advantage. - Avi"
				return jsonify({ 'reply': f"{reply}\n\n{quote}" })
		except Exception as e:
			print(f"Error handling chart query: {e}")
			pass

	# Try direct market query first for fast deterministic answers
	market_reply = try_market_query(user_message)
	if market_reply:
		# Ensure quote is appended even for direct replies
		try:
			quote = (openai_client.signature_quote if openai_client else "Never get too greedy, the moment you do that you've lost your advantage. - Avi")
		except Exception:
			quote = "Never get too greedy, the moment you do that you've lost your advantage. - Avi"
		return jsonify({ 'reply': f"{market_reply}\n\n{quote}" })


	# Prefer Gemini if available, else OpenAI, else Ollama
	if 'gemini_client' in globals() and gemini_client is not None:
		try:
			base_msgs = [
				{"role":"system","content":"You are an analytical cryptocurrency trading strategist. Provide subjective, logical analysis with specific scenarios and expected outcomes. Avoid obvious facts - instead give strategic insights with multiple potential scenarios. When asked about trading decisions, provide:\n\n1. BULLISH SCENARIO: What could drive price up, probability assessment, and expected outcomes\n2. BEARISH SCENARIO: What could drive price down, probability assessment, and expected outcomes\n3. NEUTRAL SCENARIO: Sideways movement factors and implications\n4. STRATEGIC RECOMMENDATION: Based on risk/reward analysis\n\nAlways include specific price targets, timeframes, and risk factors. Be analytical, not generic. If no coin is mentioned, ask for clarification. Focus on actionable insights with expected outcomes."},
				{"role":"user","content":user_message}
			]
			response_text = gemini_client.chat(base_msgs if not history else base_msgs[:1] + history[-6:] + base_msgs[1:])
			if response_text and isinstance(response_text, str):
				return jsonify({ 'reply': response_text })
		except Exception:
			pass

	if openai_client is not None:
		try:
			response_text = openai_client.generate_intelligent_response(user_message, payload, history=history)
			# If the client returned an error string, fall through to Ollama
			if isinstance(response_text, str) and response_text.strip().lower().startswith('error'):
				raise RuntimeError(response_text)
			return jsonify({ 'reply': response_text })
		except Exception as e:
			# Fall through to Ollama on error
			pass

	# Ollama fallback
	try:
		ollama_url = f"{Config.OLLAMA_BASE_URL}/api/generate"
		prompt = f"You are a helpful assistant. User: {user_message}"
		resp = requests.post(ollama_url, json={
			"model": Config.OLLAMA_MODEL,
			"prompt": prompt,
			"stream": False
		}, timeout=30)
		if not resp.ok:
			return jsonify({ 'error': f'Ollama error: {resp.text}' }), 502
		data = resp.json()
		text = data.get('response') or data.get('message', {}).get('content') or ''
		if not text:
			return jsonify({ 'error': 'Empty response from Ollama' }), 502
		return jsonify({ 'reply': text })
	except Exception as e:
		return jsonify({ 'error': f'No AI backend available: {e}' }), 500

@app.route('/signal', methods=['POST'])
def signal():
	data = request.get_json(silent=True) or {}
	msg = (data.get('message') or '').strip()
	if not msg:
		return jsonify({ 'error': 'Missing message' }), 400
	text = msg.lower()
	symbol = _extract_symbol_from_text(text)
	if not symbol:
		return jsonify({ 'error': 'No symbol found' }), 400
	kl = binance.get_klines(symbol, interval='1h', limit=240)
	if not kl or len(kl) < 50:
		return jsonify({ 'error': 'Not enough candles' }), 502
	res = analyze(kl)
	if 'error' in res:
		return jsonify({ 'error': res['error'] }), 502

	# Build an explanatory message with do's & don'ts
	atr_level = 'low' if res['atr_pct'] < 1 else ('moderate' if res['atr_pct'] < 2 else 'high')
	context = []
	context.append(f"Trend: {res['trend']} (SMA50 {res['sma50']:.4f} vs SMA200 {res['sma200']:.4f})")
	context.append(f"Volatility: {res['atr_pct']:.2f}% ATR ({atr_level})")
	context.append(f"Support/Resistance: {res['support']:.4f} / {res['resistance']:.4f}")

	rec = res['signal'].upper()
	lines = [f"{symbol} — Recommendation: {rec}"]
	lines.extend(context)

	# Do/Don't lists
	dos = []
	donts = []
	if res['signal'] == 'buy':
		dos.append(f"Consider entry near support (~{res['support']:.4f}); use staggered buys")
		dos.append("Place a stop slightly below support; size smaller if volatility is high")
		donts.append("Chase breakouts far above support without confirmation")
		donts.append("Over-leverage in high volatility conditions")
	elif res['signal'] == 'sell':
		dos.append(f"Consider trimming near resistance (~{res['resistance']:.4f})")
		dos.append("Set a stop slightly above resistance if shorting or hedging")
		donts.append("Fight a strong uptrend without a clear rejection")
		donts.append("Ignore risk controls during spikes")
	else:  # hold
		dos.append("Wait for a clearer trend (SMA50/200 alignment) or retest of S/R")
		dos.append("Set alerts around support and resistance; reassess on break or bounce")
		donts.append("Enter large positions in sideways/unclear conditions")

	if dos:
		lines.append("Do:")
		for d in dos:
			lines.append(f"- {d}")
	if donts:
		lines.append("Don't:")
		for d in donts:
			lines.append(f"- {d}")

	reply = "\n".join(lines)
	# Journal decision (paper)
	append_entry({ 'type': 'signal', 'symbol': symbol, 'analysis': res, 'reply': reply })
	return jsonify({ 'symbol': symbol, 'analysis': res, 'reply': reply })

@app.route('/backtest', methods=['POST'])
def backtest():
	data = request.get_json(silent=True) or {}
	msg = (data.get('message') or '').strip()
	text = msg.lower()
	symbol = _extract_symbol_from_text(text)
	if not symbol:
		return jsonify({ 'error': 'No symbol found' }), 400
	interval = '1h'
	kl = binance.get_klines(symbol, interval=interval, limit=600)
	if not kl or len(kl) < 60:
		return jsonify({ 'error': 'Not enough candles for backtest' }), 502
	res = simulate_trades(kl)
	append_entry({ 'type': 'backtest', 'symbol': symbol, 'interval': interval, 'result': res })
	# Compose a brief summary
	m = res['metrics']
	summary = f"Backtest {symbol} {interval} — Final equity {res['final_equity']:.3f} | Win rate {m['win_rate_pct']:.1f}% | PF {m['profit_factor']:.2f} | Sharpe {m['sharpe']:.2f} | Max DD {m['max_drawdown_pct']:.1f}% | Trades {len(res['trades'])}"
	return jsonify({ 'symbol': symbol, 'interval': interval, 'summary': summary, 'result': res })

@app.route('/journal', methods=['GET'])
def journal_get():
	limit = int(request.args.get('limit', '50'))
	return jsonify({ 'entries': read_entries(limit) })

# =====================
# Live Alerts (background)
# =====================
alert_thread = None
alert_running = False
alert_symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']
alert_interval_seconds = 60
last_signal_for_symbol = {}

def _alert_loop():
	global alert_running
	while alert_running:
		try:
			for sym in list(alert_symbols):
				kl = binance.get_klines(sym, interval='1h', limit=240)
				if not kl or len(kl) < 60:
					continue
				res = analyze(kl)
				if 'error' in res:
					continue
				prev = last_signal_for_symbol.get(sym)
				curr = res.get('signal')
				if curr in ('buy','sell') and curr != prev:
					price = res.get('close')
					msg = f"Trade Signal: {curr.upper()} {sym} at ${price:,.4f}"
					print(msg)
					append_entry({ 'type': 'alert', 'symbol': sym, 'signal': curr, 'price': price, 'analysis': res, 'message': msg })
					last_signal_for_symbol[sym] = curr
		except Exception as e:
			print(f"Alert loop error: {e}")
		finally:
			time.sleep(alert_interval_seconds)

@app.route('/alerts/start', methods=['POST'])
def alerts_start():
	global alert_thread, alert_running, alert_symbols, alert_interval_seconds
	data = request.get_json(silent=True) or {}
	if 'symbols' in data and isinstance(data['symbols'], list):
		alert_symbols = [ _normalize_symbol(s) for s in data['symbols'] ]
	if 'interval_seconds' in data:
		try:
			alert_interval_seconds = max(15, int(data['interval_seconds']))
		except Exception:
			pass
	if alert_running:
		return jsonify({ 'status': 'already_running', 'symbols': alert_symbols, 'interval_seconds': alert_interval_seconds })
	alert_running = True
	alert_thread = threading.Thread(target=_alert_loop, daemon=True)
	alert_thread.start()
	return jsonify({ 'status': 'started', 'symbols': alert_symbols, 'interval_seconds': alert_interval_seconds })

@app.route('/alerts/stop', methods=['POST'])
def alerts_stop():
	global alert_running
	alert_running = False
	return jsonify({ 'status': 'stopping' })

@app.route('/alerts/status', methods=['GET'])
def alerts_status():
	return jsonify({ 'running': alert_running, 'symbols': alert_symbols, 'last_signal': last_signal_for_symbol })

@app.route('/marketinfo', methods=['POST'])
def marketinfo():
	data = request.get_json(silent=True) or {}
	msg = (data.get('message') or '').strip()
	if not msg:
		return jsonify({ 'error': 'Missing message' }), 400
	text = msg.lower()
	# Reuse symbol extraction from earlier helper
	symbol = _extract_symbol_from_text(text)
	if not symbol:
		return jsonify({ 'error': 'No symbol found' }), 400
	# Optimized: Use CoinGecko first for comprehensive data, then fallback to Binance for price
	result = { 'symbol': symbol }
	
	# Try CoinGecko first (has market cap, supply, and price)
	try:
		if coingecko:
			cg = coingecko.get_market_info(symbol)
			if cg:
				result.update({
					'price': cg.get('price'),
					'market_cap': cg.get('market_cap'),
					'circulating_supply': cg.get('circulating_supply'),
					'total_supply': cg.get('total_supply'),
					'fdv': cg.get('fully_diluted_valuation'),
					'name': cg.get('name'),
					'change_percent': cg.get('price_change_percentage_24h')
				})
	except Exception as e:
		print(f"CoinGecko error: {e}")
		pass
	
	# Fallback to Binance for price if CoinGecko failed
	if 'price' not in result or result['price'] is None:
		try:
			if binance:
				# Normalize symbol for Binance API
				binance_symbol = _normalize_symbol(symbol)
				info = binance.get_24h_change(binance_symbol)
				if info:
					result['price'] = info.get('price')
					result['change_percent'] = info.get('change_percent')
		except Exception as e:
			print(f"Binance fallback error: {e}")
			pass
	if len(result.keys()) <= 1:
		error_msg = f"No market data available for {symbol}"
		if not coingecko:
			error_msg += " (CoinGecko client not initialized)"
		if not binance:
			error_msg += " (Binance client not initialized)"
		return jsonify({ 'error': error_msg }), 502
	return jsonify(result)

@app.route('/chart', methods=['POST'])
def chart():
	"""Get historical OHLC data for charting using Moralis"""
	data = request.get_json(silent=True) or {}
	msg = (data.get('message') or '').strip()
	interval = data.get('interval', '1d')
	days = data.get('days', 30)
	
	if not msg:
		return jsonify({ 'error': 'Missing message' }), 400
	
	text = msg.lower()
	symbol = _extract_symbol_from_text(text)
	if not symbol:
		return jsonify({ 'error': 'No symbol found' }), 400
	
	# Validate interval
	valid_intervals = ['1m', '5m', '15m', '1h', '4h', '1d']
	if interval not in valid_intervals:
		interval = '1d'
	
	# Validate days (max limits based on interval)
	max_days = {
		'1m': 7, '5m': 30, '15m': 30,
		'1h': 90, '4h': 90,
		'1d': 365
	}
	days = min(days, max_days.get(interval, 30))
	
	result = { 'symbol': symbol, 'interval': interval, 'days': days }
	
	# Try Moralis first for OHLC data
	try:
		if moralis:
			ohlc_data = moralis.get_ohlcv(symbol, interval, days)
			if ohlc_data and ohlc_data.get('data'):
				result.update({
					'data': ohlc_data['data'],
					'count': ohlc_data['count'],
					'source': 'moralis'
				})
				return jsonify(result)
	except Exception as e:
		print(f"Error fetching OHLC data from Moralis: {e}")
	
	# Fallback to Binance for basic historical data
	try:
		if binance:
			# Map interval to Binance format
			binance_interval_map = {
				'1m': '1m', '5m': '5m', '15m': '15m',
				'1h': '1h', '4h': '4h', '1d': '1d'
			}
			binance_interval = binance_interval_map.get(interval, '1d')
			
			# Calculate limit based on days and interval
			limits = {
				'1m': min(days * 24 * 60, 1000),
				'5m': min(days * 24 * 12, 1000),
				'15m': min(days * 24 * 4, 1000),
				'1h': min(days * 24, 1000),
				'4h': min(days * 6, 1000),
				'1d': min(days, 1000)
			}
			limit = limits.get(interval, 1000)
			
			klines = binance.get_klines(symbol, interval=binance_interval, limit=limit)
			if klines:
				formatted_data = []
				for kline in klines:
					formatted_data.append({
						'timestamp': kline[0],
						'open': float(kline[1]),
						'high': float(kline[2]),
						'low': float(kline[3]),
						'close': float(kline[4]),
						'volume': float(kline[5])
					})
				
				result.update({
					'data': formatted_data,
					'count': len(formatted_data),
					'source': 'binance'
				})
				return jsonify(result)
	except Exception as e:
		print(f"Error fetching historical data from Binance: {e}")
	
	return jsonify({ 'error': 'No historical data available' }), 502

@app.route('/search', methods=['POST'])
def search_tokens():
	"""Search for tokens by name or symbol across Binance and Moralis"""
	data = request.get_json(silent=True) or {}
	query = (data.get('query') or '').strip()
	limit = min(int(data.get('limit', 20)), 50)  # Cap at 50 results
	
	if not query:
		return jsonify({ 'error': 'Missing query' }), 400
	
	results = {
		'query': query,
		'binance_results': [],
		'moralis_results': [],
		'total_found': 0
	}
	
	# Search Binance
	if binance:
		try:
			binance_matches = binance.search_symbols(query, limit=limit)
			if binance_matches:
				results['binance_results'] = binance_matches
		except Exception as e:
			print(f"Error searching Binance: {e}")
	
	# Search Moralis (if API key available)
	if moralis and moralis.api_key:
		try:
			moralis_matches = moralis.search_tokens(query, limit=limit)
			if moralis_matches:
				results['moralis_results'] = moralis_matches
		except Exception as e:
			print(f"Error searching Moralis: {e}")
	
	results['total_found'] = len(results['binance_results']) + len(results['moralis_results'])
	
	return jsonify(results)

@app.route('/symbols', methods=['GET'])
def get_all_symbols():
	"""Get all available trading symbols from Binance"""
	limit = min(int(request.args.get('limit', 100)), 1000)  # Cap at 1000
	
	if not binance:
		return jsonify({ 'error': 'Binance client not available' }), 503
	
	try:
		all_symbols = binance.get_all_symbols()
		if not all_symbols:
			return jsonify({ 'error': 'No symbols available' }), 502
		
		# Filter and limit results
		usdt_symbols = [s for s in all_symbols if s['quoteAsset'] == 'USDT'][:limit]
		
		return jsonify({
			'total_symbols': len(all_symbols),
			'usdt_symbols': usdt_symbols,
			'count': len(usdt_symbols)
		})
	except Exception as e:
		return jsonify({ 'error': f'Error fetching symbols: {e}' }), 500

if __name__ == '__main__':
	app.run(host='127.0.0.1', port=5050, debug=True)

