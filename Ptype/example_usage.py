#!/usr/bin/env python3
"""
Example usage of the Crypto Assistant components
"""

import time
from datetime import datetime

# Import the assistant components
from crypto_assistant import CryptoAssistant
from binance_client import BinanceClient
from reddit_client import RedditClient
from twitter_client import TwitterClient
from openai_client import OpenAIClient
from notification_system import NotificationSystem

def example_binance_usage():
    """Example of using Binance client"""
    print("🔍 Example: Binance API Usage")
    print("-" * 40)
    
    client = BinanceClient()
    
    # Get current price for Bitcoin
    btc_price = client.get_current_price('BTCUSDT')
    if btc_price:
        print(f"Bitcoin price: ${btc_price:,.2f}")
    
    # Get 24h data for Ethereum
    eth_data = client.get_24h_change('ETHUSDT')
    if eth_data:
        print(f"Ethereum 24h change: {eth_data['change_percent']:.2f}%")
        print(f"Ethereum volume: {eth_data['volume']:,.2f}")
    
    print()

def example_reddit_usage():
    """Example of using Reddit client"""
    print("🔍 Example: Reddit API Usage")
    print("-" * 40)
    
    try:
        client = RedditClient()
        
        # Get recent posts from r/CryptoCurrency
        posts = client.get_recent_posts('CryptoCurrency', limit=5)
        print(f"Found {len(posts)} recent posts from r/CryptoCurrency")
        
        for i, post in enumerate(posts[:3], 1):
            print(f"{i}. {post['title'][:60]}...")
            print(f"   Score: {post['score']}, Comments: {post['num_comments']}")
        
        # Calculate sentiment
        sentiment = client.calculate_sentiment_score(posts, [])
        print(f"Sentiment score: {sentiment['sentiment_score']:.2f}")
        
    except Exception as e:
        print(f"Reddit API error (likely missing credentials): {e}")
    
    print()

def example_twitter_usage():
    """Example of using Twitter client"""
    print("🔍 Example: Twitter API Usage")
    print("-" * 40)
    
    try:
        client = TwitterClient()
        
        # Get crypto tweets
        tweets = client.get_crypto_tweets(max_results=5)
        print(f"Found {len(tweets)} crypto-related tweets")
        
        for i, tweet in enumerate(tweets[:3], 1):
            print(f"{i}. {tweet['text'][:60]}...")
            print(f"   Likes: {tweet['like_count']}, Retweets: {tweet['retweet_count']}")
        
        # Analyze sentiment
        sentiment = client.analyze_tweet_sentiment(tweets)
        print(f"Sentiment score: {sentiment['sentiment_score']:.2f}")
        
    except Exception as e:
        print(f"Twitter API error (likely missing credentials): {e}")
    
    print()

def example_openai_usage():
    """Example of using OpenAI client"""
    print("🔍 Example: OpenAI API Usage")
    print("-" * 40)
    
    try:
        client = OpenAIClient()
        
        # Sample data for analysis
        sample_data = {
            'timestamp': datetime.now(),
            'price_data': {
                'BTCUSDT': 45000.00,
                'ETHUSDT': 3000.00
            },
            'reddit_data': {
                'subreddits': {
                    'CryptoCurrency': {
                        'sentiment': {'sentiment_score': 0.7},
                        'crypto_post_count': 25
                    }
                }
            },
            'twitter_data': {
                'crypto_sentiment': {'sentiment_score': 0.5, 'total_tweets': 100}
            }
        }
        
        # Generate insight
        insight = client.generate_insight(sample_data)
        print("AI Insight:")
        print(insight[:200] + "..." if len(insight) > 200 else insight)
        
    except Exception as e:
        print(f"OpenAI API error (likely missing credentials): {e}")
    
    print()

def example_notification_usage():
    """Example of using notification system"""
    print("🔍 Example: Notification System Usage")
    print("-" * 40)
    
    notifier = NotificationSystem()
    
    # Different types of notifications
    notifier.info("This is an info message")
    notifier.success("Operation completed successfully")
    notifier.warning("This is a warning message")
    notifier.error("This is an error message")
    
    # Price alert example
    notifier.price_alert('BTCUSDT', 45000.00, 46350.00, 3.0, "Bitcoin showing strong momentum")
    
    # Get notification stats
    stats = notifier.get_stats()
    print(f"Total notifications: {stats['total_notifications']}")
    
    print()

def example_full_assistant():
    """Example of using the full assistant (without starting it)"""
    print("🔍 Example: Full Assistant Usage")
    print("-" * 40)
    
    try:
        # Create assistant instance
        assistant = CryptoAssistant()
        
        # Get status
        status = assistant.get_status()
        print("Assistant Status:")
        for key, value in status.items():
            print(f"  {key}: {value}")
        
        # Note: We're not starting the assistant in this example
        # to avoid making actual API calls
        
    except Exception as e:
        print(f"Assistant error: {e}")
    
    print()

def main():
    """Main example function"""
    print("📚 Crypto Assistant - Example Usage")
    print("=" * 50)
    print("This script demonstrates how to use the various components")
    print("of the Crypto Assistant system.\n")
    
    # Run examples
    example_binance_usage()
    example_reddit_usage()
    example_twitter_usage()
    example_openai_usage()
    example_notification_usage()
    example_full_assistant()
    
    print("=" * 50)
    print("✅ Examples completed!")
    print("\nTo run the full assistant:")
    print("  python crypto_assistant.py")
    print("\nTo test your setup:")
    print("  python test_setup.py")

if __name__ == "__main__":
    main()
