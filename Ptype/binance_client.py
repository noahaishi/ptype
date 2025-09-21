import requests
import websocket
import json
import threading
import time
from typing import Dict, Callable, Optional
from config import Config

class BinanceClient:
    def __init__(self):
        self.base_url = Config.BINANCE_BASE_URL
        self.ws_url = Config.BINANCE_WS_URL
        self.price_data = {}
        self.callbacks = []
        self.ws = None
        self.running = False
        
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        try:
            url = f"{self.base_url}/ticker/price"
            params = {'symbol': symbol.upper()}
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return float(data['price'])
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None
    
    def get_24h_change(self, symbol: str) -> Optional[Dict]:
        """Get 24h price change data for a symbol"""
        try:
            url = f"{self.base_url}/ticker/24hr"
            params = {'symbol': symbol.upper()}
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return {
                'symbol': data['symbol'],
                'price': float(data['lastPrice']),
                'change': float(data['priceChange']),
                'change_percent': float(data['priceChangePercent']),
                'volume': float(data['volume']),
                'high': float(data['highPrice']),
                'low': float(data['lowPrice'])
            }
        except Exception as e:
            print(f"Error fetching 24h data for {symbol}: {e}")
            return None

    def get_klines(self, symbol: str, interval: str = '1h', limit: int = 200) -> Optional[list]:
        """Fetch historical candle data (open time, open, high, low, close, volume).
        Returns list of dicts with numeric fields.
        """
        try:
            url = f"{self.base_url}/klines"
            params = {'symbol': symbol.upper(), 'interval': interval, 'limit': min(max(int(limit), 1), 1000)}
            response = requests.get(url, params=params)
            response.raise_for_status()
            raw = response.json()
            klines = []
            for k in raw:
                klines.append({
                    'open_time': k[0],
                    'open': float(k[1]),
                    'high': float(k[2]),
                    'low': float(k[3]),
                    'close': float(k[4]),
                    'volume': float(k[5])
                })
            return klines
        except Exception as e:
            print(f"Error fetching klines for {symbol}: {e}")
            return None
    
    def add_price_callback(self, callback: Callable):
        """Add a callback function to be called when price data is received"""
        self.callbacks.append(callback)
    
    def on_message(self, ws, message):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            if 'c' in data and 's' in data:  # price and symbol
                symbol = data['s']
                price = float(data['c'])
                self.price_data[symbol] = price
                
                # Call all registered callbacks
                for callback in self.callbacks:
                    try:
                        callback(symbol, price, data)
                    except Exception as e:
                        print(f"Error in price callback: {e}")
        except Exception as e:
            print(f"Error processing WebSocket message: {e}")
    
    def on_error(self, ws, error):
        """Handle WebSocket errors"""
        print(f"WebSocket error: {error}")
    
    def on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close"""
        print("WebSocket connection closed")
        self.running = False
    
    def on_open(self, ws):
        """Handle WebSocket open"""
        print("WebSocket connection opened")
        self.running = True
    
    def start_price_stream(self, symbols: list):
        """Start streaming price data for given symbols"""
        if self.ws:
            self.ws.close()
        
        # Create stream names for Binance WebSocket
        streams = [f"{symbol.lower()}@ticker" for symbol in symbols]
        stream_url = f"{self.ws_url}{'/'.join(streams)}"
        
        self.ws = websocket.WebSocketApp(
            stream_url,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close,
            on_open=self.on_open
        )
        
        # Start WebSocket in a separate thread
        ws_thread = threading.Thread(target=self.ws.run_forever)
        ws_thread.daemon = True
        ws_thread.start()
        
        return ws_thread
    
    def stop_price_stream(self):
        """Stop the price stream"""
        if self.ws:
            self.ws.close()
        self.running = False
    
    def get_price_data(self, symbol: str) -> Optional[float]:
        """Get current price data from memory"""
        return self.price_data.get(symbol.upper())
    
    def is_running(self) -> bool:
        """Check if price stream is running"""
        return self.running
    
    def get_exchange_info(self) -> Optional[Dict]:
        """Get exchange trading rules and symbol information"""
        try:
            url = f"{self.base_url}/exchangeInfo"
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching exchange info: {e}")
            return None
    
    def get_all_symbols(self) -> Optional[list]:
        """Get all available trading symbols from Binance"""
        try:
            exchange_info = self.get_exchange_info()
            if not exchange_info:
                return None
            
            symbols = []
            for symbol_info in exchange_info.get('symbols', []):
                if symbol_info.get('status') == 'TRADING':
                    symbols.append({
                        'symbol': symbol_info['symbol'],
                        'baseAsset': symbol_info['baseAsset'],
                        'quoteAsset': symbol_info['quoteAsset'],
                        'status': symbol_info['status']
                    })
            return symbols
        except Exception as e:
            print(f"Error fetching all symbols: {e}")
            return None
    
    def search_symbols(self, query: str, limit: int = 20) -> Optional[list]:
        """Search for symbols matching a query string"""
        try:
            all_symbols = self.get_all_symbols()
            if not all_symbols:
                return None
            
            query_upper = query.upper()
            matches = []
            
            for symbol_info in all_symbols:
                symbol = symbol_info['symbol']
                base_asset = symbol_info['baseAsset']
                
                # Match against symbol or base asset
                if (query_upper in symbol or 
                    query_upper in base_asset or
                    symbol.startswith(query_upper) or
                    base_asset.startswith(query_upper)):
                    matches.append(symbol_info)
                    
                    if len(matches) >= limit:
                        break
            
            return matches
        except Exception as e:
            print(f"Error searching symbols: {e}")
            return None
    
    def validate_symbol(self, symbol: str) -> bool:
        """Check if a symbol exists and is trading on Binance"""
        try:
            info = self.get_24h_change(symbol)
            return info is not None
        except Exception:
            return False