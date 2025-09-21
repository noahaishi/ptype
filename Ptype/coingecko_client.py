import requests
import time
from typing import Optional, Dict
from config import Config

class CoinGeckoClient:
	def __init__(self):
		self.base_url = Config.COINGECKO_BASE_URL.rstrip('/')
		# Basic symbol -> coingecko id mapping; extend as needed
		self.symbol_to_id = {
			'BTC': 'bitcoin', 'ETH': 'ethereum', 'BNB': 'binancecoin', 'SOL': 'solana', 'XRP': 'ripple',
			'DOGE': 'dogecoin', 'ADA': 'cardano', 'MATIC': 'matic-network', 'ARB': 'arbitrum', 'OP': 'optimism',
			'AVAX': 'avalanche-2', 'LINK': 'chainlink', 'DOT': 'polkadot', 'TRX': 'tron', 'ATOM': 'cosmos',
			'LTC': 'litecoin', 'PEPE': 'pepe', 'SHIB': 'shiba-inu', 'UNI': 'uniswap', 'AAVE': 'aave',
			'COMP': 'compound-governance-token', 'SUSHI': 'sushi', 'CRV': 'curve-dao-token', '1INCH': '1inch',
			'YFI': 'yearn-finance', 'BAL': 'balancer', 'SNX': 'synthetix-network-token', 'MKR': 'maker'
		}
		# Simple cache to avoid repeated API calls
		self._cache = {}
		self._cache_ttl = 30  # 30 seconds cache

	def map_symbol(self, symbol: str) -> Optional[str]:
		if not symbol:
			return None
		s = symbol.upper().replace('USDT', '')
		return self.symbol_to_id.get(s)

	def _session(self) -> requests.Session:
		s = requests.Session()
		s.headers.update({
			'Accept': 'application/json',
			'User-Agent': 'Ptype-Agent/1.0 (+https://example.local)'
		})
		return s

	def get_market_info(self, symbol: str) -> Optional[Dict]:
		# Check cache first
		now = time.time()
		cache_key = symbol.upper()
		if cache_key in self._cache:
			cached_data, cached_time = self._cache[cache_key]
			if now - cached_time < self._cache_ttl:
				return cached_data
		
		cg_id = self.map_symbol(symbol)
		if not cg_id:
			print(f"CoinGecko: No mapping found for symbol {symbol}")
			return None
		try:
			sess = self._session()
			url = f"{self.base_url}/coins/markets"
			params = { 'vs_currency': 'usd', 'ids': cg_id }
			r = sess.get(url, params=params, timeout=8)
			if not r.ok:
				# Try fallback endpoint
				result = self._get_market_info_fallback(sess, cg_id, symbol)
				if result:
					self._cache[cache_key] = (result, now)
				return result
			data = r.json()
			if not isinstance(data, list) or not data:
				result = self._get_market_info_fallback(sess, cg_id, symbol)
				if result:
					self._cache[cache_key] = (result, now)
				return result
			row = data[0]
			result = {
				'symbol': symbol.upper(),
				'name': row.get('name'),
				'price': row.get('current_price'),
				'market_cap': row.get('market_cap'),
				'circulating_supply': row.get('circulating_supply'),
				'total_supply': row.get('total_supply'),
				'fully_diluted_valuation': row.get('fully_diluted_valuation'),
				'price_change_percentage_24h': row.get('price_change_percentage_24h'),
			}
			# Cache successful result
			self._cache[cache_key] = (result, now)
			return result
		except Exception as e:
			print(f"CoinGecko primary API error for {symbol}: {e}")
			# Final fallback
			try:
				sess = self._session()
				result = self._get_market_info_fallback(sess, cg_id, symbol)
				if result:
					self._cache[cache_key] = (result, now)
				return result
			except Exception as fallback_e:
				print(f"CoinGecko fallback API error for {symbol}: {fallback_e}")
				return None

	def _get_market_info_fallback(self, sess: requests.Session, cg_id: str, symbol: str) -> Optional[Dict]:
		url = f"{self.base_url}/coins/{cg_id}"
		params = {
			'localization': 'false',
			'tickers': 'false',
			'market_data': 'true',
			'community_data': 'false',
			'developer_data': 'false',
			'sparkline': 'false'
		}
		r = sess.get(url, params=params, timeout=10)
		if not r.ok:
			print(f"CoinGecko fallback API returned {r.status_code}: {r.text[:200]}")
			return None
		j = r.json() or {}
		md = j.get('market_data') or {}
		return {
			'symbol': symbol.upper(),
			'name': (j.get('name') or '').strip() or None,
			'price': (md.get('current_price') or {}).get('usd'),
			'market_cap': (md.get('market_cap') or {}).get('usd'),
			'circulating_supply': md.get('circulating_supply'),
			'total_supply': md.get('total_supply'),
			'fully_diluted_valuation': (md.get('fully_diluted_valuation') or {}).get('usd'),
			'price_change_percentage_24h': md.get('price_change_percentage_24h'),
		}
