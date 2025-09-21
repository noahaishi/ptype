import time
import threading
from typing import Dict, List, Callable, Optional
from datetime import datetime
from config import Config
from binance_client import BinanceClient
from openai_client import OpenAIClient

class PriceAlertSystem:
    def __init__(self):
        self.binance_client = BinanceClient()
        self.openai_client = OpenAIClient()
        self.price_history = {}
        self.alert_callbacks = []
        self.running = False
        self.alert_thread = None
        self.hawk_tuah_symbol = Config.HAWK_TUAH_SYMBOL
        self.alert_threshold = Config.PRICE_ALERT_THRESHOLD
        
    def add_alert_callback(self, callback: Callable):
        """Add a callback function to be called when price alerts are triggered"""
        self.alert_callbacks.append(callback)
    
    def start_monitoring(self, symbols: List[str]):
        """Start monitoring prices for given symbols"""
        self.running = True
        
        # Start price streaming
        self.binance_client.start_price_stream(symbols)
        
        # Add price callback for monitoring
        self.binance_client.add_price_callback(self._on_price_update)
        
        # Start alert checking thread
        self.alert_thread = threading.Thread(target=self._monitor_prices)
        self.alert_thread.daemon = True
        self.alert_thread.start()
        
        print(f"Started monitoring prices for: {', '.join(symbols)}")
    
    def stop_monitoring(self):
        """Stop monitoring prices"""
        self.running = False
        self.binance_client.stop_price_stream()
        if self.alert_thread:
            self.alert_thread.join(timeout=5)
        print("Stopped price monitoring")
    
    def _on_price_update(self, symbol: str, price: float, data: Dict):
        """Handle price updates from WebSocket"""
        current_time = datetime.now()
        
        # Store price history
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': current_time,
            'data': data
        })
        
        # Keep only last 100 price points to manage memory
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
        
        # Check for alerts
        self._check_price_alerts(symbol, price)
    
    def _monitor_prices(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Check prices every 30 seconds as backup
                time.sleep(Config.PRICE_CHECK_INTERVAL)
                
                if not self.binance_client.is_running():
                    print("WebSocket disconnected, attempting to reconnect...")
                    # Try to reconnect
                    self.binance_client.start_price_stream([self.hawk_tuah_symbol])
                
            except Exception as e:
                print(f"Error in price monitoring: {e}")
                time.sleep(5)  # Wait before retrying
    
    def _check_price_alerts(self, symbol: str, current_price: float):
        """Check if price alerts should be triggered"""
        if symbol.upper() != self.hawk_tuah_symbol.upper():
            return
        
        # Get price history for this symbol
        if symbol not in self.price_history or len(self.price_history[symbol]) < 2:
            return
        
        # Get previous price (from 1 minute ago or earlier)
        current_time = datetime.now()
        one_minute_ago = current_time.timestamp() - 60
        
        previous_prices = [
            entry for entry in self.price_history[symbol]
            if entry['timestamp'].timestamp() <= one_minute_ago
        ]
        
        if not previous_prices:
            return
        
        # Use the most recent previous price
        previous_price = previous_prices[-1]['price']
        
        # Calculate percentage change
        if previous_price > 0:
            change_percent = ((current_price - previous_price) / previous_price) * 100
            
            # Check if change exceeds threshold
            if change_percent >= (self.alert_threshold * 100):  # Convert to percentage
                self._trigger_alert(symbol, previous_price, current_price, change_percent)
    
    def _trigger_alert(self, symbol: str, old_price: float, new_price: float, change_percent: float):
        """Trigger a price alert"""
        alert_data = {
            'symbol': symbol,
            'old_price': old_price,
            'new_price': new_price,
            'change_percent': change_percent,
            'timestamp': datetime.now(),
            'alert_type': 'price_increase'
        }
        
        print(f"🚨 PRICE ALERT: {symbol} increased by {change_percent:.2f}%!")
        print(f"   Previous: ${old_price:.6f}")
        print(f"   Current:  ${new_price:.6f}")
        
        # Generate AI insight for the alert
        try:
            insight = self.openai_client.generate_price_alert_insight(
                symbol, old_price, new_price, change_percent
            )
            alert_data['ai_insight'] = insight
            print(f"   AI Insight: {insight}")
        except Exception as e:
            print(f"   Error generating insight: {e}")
            alert_data['ai_insight'] = f"Price increased by {change_percent:.2f}%"
        
        # Call all registered callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                print(f"Error in alert callback: {e}")
    
    def get_price_history(self, symbol: str, minutes: int = 60) -> List[Dict]:
        """Get price history for a symbol within the last N minutes"""
        if symbol not in self.price_history:
            return []
        
        current_time = datetime.now()
        cutoff_time = current_time.timestamp() - (minutes * 60)
        
        return [
            entry for entry in self.price_history[symbol]
            if entry['timestamp'].timestamp() >= cutoff_time
        ]
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        return self.binance_client.get_current_price(symbol)
    
    def get_24h_data(self, symbol: str) -> Optional[Dict]:
        """Get 24-hour data for a symbol"""
        return self.binance_client.get_24h_change(symbol)
    
    def is_monitoring(self) -> bool:
        """Check if price monitoring is active"""
        return self.running and self.binance_client.is_running()
    
    def get_alert_stats(self) -> Dict:
        """Get statistics about price alerts"""
        total_alerts = 0
        symbols_monitored = list(self.price_history.keys())
        
        # Count alerts in the last 24 hours
        current_time = datetime.now()
        twenty_four_hours_ago = current_time.timestamp() - (24 * 60 * 60)
        
        for symbol, history in self.price_history.items():
            recent_entries = [
                entry for entry in history
                if entry['timestamp'].timestamp() >= twenty_four_hours_ago
            ]
            total_alerts += len(recent_entries)
        
        return {
            'monitoring_active': self.is_monitoring(),
            'symbols_monitored': symbols_monitored,
            'total_price_updates_24h': total_alerts,
            'alert_threshold': self.alert_threshold,
            'hawk_tuah_symbol': self.hawk_tuah_symbol
        }
