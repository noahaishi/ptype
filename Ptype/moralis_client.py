import requests
from typing import Optional, Dict
from config import Config

class MoralisClient:
	def __init__(self):
		self.base_url = Config.MORALIS_BASE_URL.rstrip('/')
		self.api_key = Config.MORALIS_API_KEY
		# Minimal symbol->contract mapping for popular tokens (Ethereum mainnet)
		self.symbol_to_address = {
			'ETH': '0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee', # native eth placeholder in Moralis
			'USDT': '0xdac17f958d2ee523a2206206994597c13d831ec7',
			'USDC': '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48',
			'LINK': '0x514910771af9ca656af840dff83e8264ecf986ca',
			'MATIC': '0x7d1afa7b718fb893db30a3abc0cfc608aacfebb0',
			'AAVE': '0x7fc66500c84a76ad7e9c93437bfc5ac33e2ddae9',
			'COMP': '0xc00e94cb662c3520282e6f5717214004a7f26888',
			'SNX': '0xc011a73ee8576fb46f5e1c5751ca3b9fe0af2a6f',
			'UNI': '0x1f9840a85d5af5bf1d1762f925bdaddc4201f984',
			'MKR': '0x9f8f72aa9304c8b593d555f12ef6589cc3a579a2'
		}

	def _session(self) -> Optional[requests.Session]:
		if not self.api_key:
			return None
		s = requests.Session()
		s.headers.update({
			'X-API-Key': self.api_key,
			'Accept': 'application/json'
		})
		return s

	def map_symbol(self, symbol: str) -> Optional[str]:
		if not symbol:
			return None
		s = symbol.upper().replace('USDT', '')
		return self.symbol_to_address.get(s)
	
	def search_tokens(self, query: str, limit: int = 20) -> Optional[list]:
		"""Search for tokens by name or symbol using Moralis API"""
		sess = self._session()
		if sess is None:
			return None
		try:
			url = f"{self.base_url}/erc20/search"
			params = {
				'chain': 'eth',
				'q': query,
				'limit': limit
			}
			r = sess.get(url, params=params, timeout=15)
			if not r.ok:
				return None
			return r.json()
		except Exception:
			return None
	
	def get_token_metadata(self, address: str) -> Optional[Dict]:
		"""Get token metadata by contract address"""
		sess = self._session()
		if sess is None:
			return None
		try:
			url = f"{self.base_url}/erc20/metadata"
			params = {
				'chain': 'eth',
				'addresses': [address]
			}
			r = sess.get(url, params=params, timeout=15)
			if not r.ok:
				return None
			data = r.json()
			return data[0] if data else None
		except Exception:
			return None

	def get_token_price(self, symbol: str) -> Optional[Dict]:
		sess = self._session()
		if sess is None:
			return None
		addr = self.map_symbol(symbol)
		if not addr:
			return None
		try:
			# Ethereum mainnet chain id: 'eth'
			url = f"{self.base_url}/erc20/{addr}/price"
			params = { 'chain': 'eth' }
			r = sess.get(url, params=params, timeout=15)
			if not r.ok:
				return None
			j = r.json() or {}
			# Moralis returns price and 24h changes, but not market cap directly for all tokens
			return {
				'price': j.get('usdPrice'),
				'price_24h_change_pct': j.get('price_change_percentage_24h'),
			}
		except Exception:
			return None
