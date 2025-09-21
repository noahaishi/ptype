#!/usr/bin/env python3
"""
Real-time AI Trading Assistant
Monitors crypto data from social media and provides insights
"""

import time
import threading
import schedule
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from config import Config
from binance_client import BinanceClient
from reddit_client import RedditClient
from twitter_client import TwitterClient
from openai_client import OpenAIClient
from price_alert_system import PriceAlertSystem
from notification_system import NotificationSystem

class CryptoAssistant:
    def __init__(self):
        self.config = Config()
        self.notification_system = NotificationSystem()
        
        # Initialize clients
        self.binance_client = BinanceClient()
        self.reddit_client = RedditClient()
        self.twitter_client = TwitterClient()
        self.openai_client = OpenAIClient()
        self.price_alert_system = PriceAlertSystem()
        
        # Data storage
        self.collected_data = {}
        self.insights_history = []
        
        # Control flags
        self.running = False
        self.data_collection_thread = None
        self.insight_generation_thread = None
        
        # Setup callbacks
        self._setup_callbacks()
        
        self.notification_system.info("Crypto Assistant initialized")
    
    def _setup_callbacks(self):
        """Setup callback functions for various events"""
        # Price alert callback
        self.price_alert_system.add_alert_callback(self._on_price_alert)
    
    def _on_price_alert(self, alert_data: Dict):
        """Handle price alert events"""
        symbol = alert_data['symbol']
        old_price = alert_data['old_price']
        new_price = alert_data['new_price']
        change_percent = alert_data['change_percent']
        ai_insight = alert_data.get('ai_insight', '')
        
        # Send notification
        self.notification_system.price_alert(
            symbol, old_price, new_price, change_percent, ai_insight
        )
    
    def start(self):
        """Start the crypto assistant"""
        if self.running:
            self.notification_system.warning("Assistant is already running")
            return
        
        self.running = True
        self.notification_system.success("Starting Crypto Assistant...")
        
        # Start price monitoring
        self._start_price_monitoring()
        
        # Start data collection
        self._start_data_collection()
        
        # Start insight generation
        self._start_insight_generation()
        
        # Start scheduled tasks
        self._start_scheduled_tasks()
        
        self.notification_system.success("Crypto Assistant started successfully")
    
    def stop(self):
        """Stop the crypto assistant"""
        if not self.running:
            self.notification_system.warning("Assistant is not running")
            return
        
        self.running = False
        self.notification_system.info("Stopping Crypto Assistant...")
        
        # Stop price monitoring
        self.price_alert_system.stop_monitoring()
        
        # Stop threads
        if self.data_collection_thread:
            self.data_collection_thread.join(timeout=5)
        if self.insight_generation_thread:
            self.insight_generation_thread.join(timeout=5)
        
        # Clear scheduled tasks
        schedule.clear()
        
        self.notification_system.success("Crypto Assistant stopped")
    
    def _start_price_monitoring(self):
        """Start price monitoring for Hawk Tuah by default"""
        try:
            # Start monitoring only Hawk Tuah by default
            symbols_to_monitor = [self.config.HAWK_TUAH_SYMBOL]
            
            self.price_alert_system.start_monitoring(symbols_to_monitor)
            self.notification_system.success(f"Started price monitoring for: {', '.join(symbols_to_monitor)}")
            
        except Exception as e:
            self.notification_system.error(f"Failed to start price monitoring: {e}")
    
    def _start_data_collection(self):
        """Start data collection from social media"""
        def collect_data():
            while self.running:
                try:
                    self.notification_system.info("Starting data collection cycle...")
                    
                    # Collect Reddit data
                    reddit_data = self._collect_reddit_data()
                    if reddit_data:
                        self.collected_data['reddit_data'] = reddit_data
                        self.notification_system.data_collected(
                            "Reddit", 
                            reddit_data.get('total_posts', 0) + reddit_data.get('total_comments', 0),
                            "posts/comments"
                        )
                    
                    # Collect Twitter data
                    twitter_data = self._collect_twitter_data()
                    if twitter_data:
                        self.collected_data['twitter_data'] = twitter_data
                        self.notification_system.data_collected(
                            "Twitter",
                            twitter_data.get('total_crypto_tweets', 0) + twitter_data.get('total_hawk_tuah_tweets', 0),
                            "tweets"
                        )
                    
                    # Collect current price data
                    price_data = self._collect_price_data()
                    if price_data:
                        self.collected_data['price_data'] = price_data
                        self.notification_system.data_collected("Binance", len(price_data), "price points")
                    
                    self.collected_data['last_collection'] = datetime.now()
                    self.notification_system.success("Data collection cycle completed")
                    
                except Exception as e:
                    self.notification_system.error(f"Error in data collection: {e}")
                
                # Wait before next collection
                time.sleep(self.config.NOTIFICATION_INTERVAL)
        
        self.data_collection_thread = threading.Thread(target=collect_data)
        self.data_collection_thread.daemon = True
        self.data_collection_thread.start()
    
    def _start_insight_generation(self):
        """Start AI insight generation"""
        def generate_insights():
            while self.running:
                try:
                    # Wait for some data to be collected
                    if not self.collected_data or 'last_collection' not in self.collected_data:
                        time.sleep(30)
                        continue
                    
                    # Check if we have enough data
                    if len(self.collected_data) < 2:  # Need at least 2 data sources
                        time.sleep(60)
                        continue
                    
                    self.notification_system.info("Generating AI insights...")
                    
                    # Generate insight
                    insight = self.openai_client.generate_insight(self.collected_data)
                    
                    if insight and not insight.startswith("Error"):
                        # Store insight
                        insight_data = {
                            'timestamp': datetime.now(),
                            'insight': insight,
                            'data_sources': list(self.collected_data.keys())
                        }
                        self.insights_history.append(insight_data)
                        
                        # Keep only last 50 insights
                        if len(self.insights_history) > 50:
                            self.insights_history = self.insights_history[-50:]
                        
                        self.notification_system.insight_generated(insight, "Multiple Sources")
                        print(f"\n{'='*80}")
                        print(f"🤖 AI INSIGHT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                        print(f"{'='*80}")
                        print(insight)
                        print(f"{'='*80}\n")
                    
                except Exception as e:
                    self.notification_system.error(f"Error generating insights: {e}")
                
                # Wait before next insight generation
                time.sleep(300)  # Generate insights every 5 minutes
        
        self.insight_generation_thread = threading.Thread(target=generate_insights)
        self.insight_generation_thread.daemon = True
        self.insight_generation_thread.start()
    
    def _start_scheduled_tasks(self):
        """Start scheduled tasks"""
        # Generate market summary every hour
        schedule.every().hour.do(self._generate_market_summary)
        
        # Run scheduled tasks in a separate thread
        def run_scheduler():
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        
        scheduler_thread = threading.Thread(target=run_scheduler)
        scheduler_thread.daemon = True
        scheduler_thread.start()
    
    def _collect_reddit_data(self) -> Optional[Dict]:
        """Collect data from Reddit"""
        try:
            return self.reddit_client.get_sentiment_data()
        except Exception as e:
            self.notification_system.error(f"Error collecting Reddit data: {e}")
            return None
    
    def _collect_twitter_data(self) -> Optional[Dict]:
        """Collect data from Twitter"""
        try:
            return self.twitter_client.get_sentiment_data()
        except Exception as e:
            self.notification_system.error(f"Error collecting Twitter data: {e}")
            return None
    
    def _collect_price_data(self) -> Optional[Dict]:
        """Collect current price data - focus on Hawk Tuah by default"""
        try:
            price_data = {}
            # Only collect Hawk Tuah data by default
            symbols = [self.config.HAWK_TUAH_SYMBOL]
            
            for symbol in symbols:
                price = self.binance_client.get_current_price(symbol)
                if price:
                    price_data[symbol] = price
                
                # Also get 24h data with volume and other stats
                day_data = self.binance_client.get_24h_change(symbol)
                if day_data:
                    price_data[f"{symbol}_24h"] = day_data
            
            return price_data
        except Exception as e:
            self.notification_system.error(f"Error collecting price data: {e}")
            return None
    
    def _collect_specific_price_data(self, symbols: list) -> Optional[Dict]:
        """Collect price data for specific symbols when requested"""
        try:
            price_data = {}
            
            for symbol in symbols:
                price = self.binance_client.get_current_price(symbol)
                if price:
                    price_data[symbol] = price
                
                # Also get 24h data with volume and other stats
                day_data = self.binance_client.get_24h_change(symbol)
                if day_data:
                    price_data[f"{symbol}_24h"] = day_data
            
            return price_data
        except Exception as e:
            self.notification_system.error(f"Error collecting specific price data: {e}")
            return None
    
    def _generate_market_summary(self):
        """Generate hourly market summary"""
        try:
            if not self.collected_data:
                return
            
            self.notification_system.info("Generating hourly market summary...")
            summary = self.openai_client.generate_market_summary(self.collected_data)
            
            if summary and not summary.startswith("Error"):
                print(f"\n{'='*80}")
                print(f"📊 MARKET SUMMARY - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"{'='*80}")
                print(summary)
                print(f"{'='*80}\n")
                
                self.notification_system.insight_generated(summary, "Market Summary")
        except Exception as e:
            self.notification_system.error(f"Error generating market summary: {e}")
    
    def get_status(self) -> Dict:
        """Get current system status"""
        return {
            'running': self.running,
            'price_monitoring': self.price_alert_system.is_monitoring(),
            'data_collection_active': self.data_collection_thread and self.data_collection_thread.is_alive(),
            'insight_generation_active': self.insight_generation_thread and self.insight_generation_thread.is_alive(),
            'last_data_collection': self.collected_data.get('last_collection'),
            'total_insights': len(self.insights_history),
            'notification_stats': self.notification_system.get_stats(),
            'price_alert_stats': self.price_alert_system.get_alert_stats()
        }
    
    def get_recent_insights(self, count: int = 10) -> List[Dict]:
        """Get recent AI insights"""
        return self.insights_history[-count:] if self.insights_history else []
    
    def get_collected_data_summary(self) -> Dict:
        """Get summary of collected data"""
        summary = {
            'last_collection': self.collected_data.get('last_collection'),
            'data_sources': list(self.collected_data.keys()),
            'total_insights': len(self.insights_history)
        }
        
        # Add data source details
        if 'reddit_data' in self.collected_data:
            reddit_data = self.collected_data['reddit_data']
            summary['reddit_posts'] = reddit_data.get('total_posts', 0)
            summary['reddit_comments'] = reddit_data.get('total_comments', 0)
        
        if 'twitter_data' in self.collected_data:
            twitter_data = self.collected_data['twitter_data']
            summary['twitter_tweets'] = twitter_data.get('total_crypto_tweets', 0)
            summary['hawk_tuah_tweets'] = twitter_data.get('total_hawk_tuah_tweets', 0)
        
        if 'price_data' in self.collected_data:
            summary['price_symbols'] = len([k for k in self.collected_data['price_data'].keys() if not k.endswith('_24h')])
        
        return summary
    
    def handle_user_prompt(self, prompt: str) -> str:
        """Handle user prompts with intelligent keyword detection"""
        try:
            # Check if user is asking about specific coins using the same logic as OpenAI client
            prompt_lower = prompt.lower()
            specific_coins = self._extract_requested_coins_from_prompt(prompt_lower)
            
            # Collect specific data if needed
            response_data = self.collected_data.copy()
            if specific_coins:
                specific_price_data = self._collect_specific_price_data(specific_coins)
                if specific_price_data:
                    # Merge with existing price data
                    if 'price_data' not in response_data:
                        response_data['price_data'] = {}
                    response_data['price_data'].update(specific_price_data)
            
            # Use the intelligent response system
            response = self.openai_client.generate_intelligent_response(prompt, response_data)
            return response
        except Exception as e:
            return f"I'm having trouble processing that right now, but here's what I can tell you: Crypto markets are always changing, and it's important to stay informed and manage risk carefully.\n\nNever get too greedy, the moment you do that you've lost your advantage. - Avi"
    
    def _extract_requested_coins_from_prompt(self, prompt_lower: str) -> List[str]:
        """Extract which specific coins the user is asking about"""
        coin_mappings = {
            'btc': 'BTCUSDT',
            'bitcoin': 'BTCUSDT',
            'eth': 'ETHUSDT', 
            'ethereum': 'ETHUSDT',
            'ltc': 'LTCUSDT',
            'litecoin': 'LTCUSDT',
            'bnb': 'BNBUSDT',
            'binance': 'BNBUSDT',
            'sol': 'SOLUSDT',
            'solana': 'SOLUSDT',
            'ada': 'ADAUSDT',
            'cardano': 'ADAUSDT',
            'dot': 'DOTUSDT',
            'polkadot': 'DOTUSDT',
            'avax': 'AVAXUSDT',
            'avalanche': 'AVAXUSDT',
            'matic': 'MATICUSDT',
            'polygon': 'MATICUSDT',
            'link': 'LINKUSDT',
            'chainlink': 'LINKUSDT',
            'uni': 'UNIUSDT',
            'uniswap': 'UNIUSDT',
            'atom': 'ATOMUSDT',
            'cosmos': 'ATOMUSDT',
            'near': 'NEARUSDT',
            'algo': 'ALGOUSDT',
            'algorand': 'ALGOUSDT',
            'hawk tuah': 'HAWKTUAHUSDT'
        }
        
        requested_coins = []
        for keyword, symbol in coin_mappings.items():
            if keyword in prompt_lower:
                requested_coins.append(symbol)
        
        return requested_coins

def main():
    """Main function to run the crypto assistant"""
    print("🚀 Starting Real-time AI Trading Assistant")
    print("=" * 50)
    
    # Check if .env file exists
    import os
    if not os.path.exists('.env'):
        print("⚠️  Warning: .env file not found!")
        print("Please create a .env file with your API keys using env_example.txt as a template")
        print("Continuing with limited functionality...")
    
    # Create and start the assistant
    assistant = CryptoAssistant()
    
    try:
        assistant.start()
        
        print("\n💬 Interactive Mode Active!")
        print("Ask me anything about crypto, trading, or market conditions!")
        print("Type 'quit' or 'exit' to stop the assistant.")
        print("=" * 50)
        
        # Interactive prompt loop
        while True:
            try:
                user_input = input("\n🤖 Your question: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    break
                
                if user_input:
                    print("\n" + "="*60)
                    response = assistant.handle_user_prompt(user_input)
                    print(response)
                    print("="*60)
                
            except KeyboardInterrupt:
                break
            except EOFError:
                break
            except Exception as e:
                print(f"Error processing input: {e}")
        
        print("\n🛑 Shutting down...")
        assistant.stop()
        print("👋 Goodbye!")
            
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        assistant.stop()
        print("👋 Goodbye!")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        assistant.stop()

if __name__ == "__main__":
    main()
