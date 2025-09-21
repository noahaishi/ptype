#!/usr/bin/env python3
"""
Test script to verify the Crypto Assistant setup
"""

import sys
import os
from dotenv import load_dotenv

def test_imports():
    """Test if all modules can be imported"""
    print("Testing imports...")
    
    try:
        import requests
        print("✅ requests")
    except ImportError as e:
        print(f"❌ requests: {e}")
        return False
    
    try:
        import praw
        print("✅ praw (Reddit)")
    except ImportError as e:
        print(f"❌ praw: {e}")
        return False
    
    try:
        import tweepy
        print("✅ tweepy (Twitter)")
    except ImportError as e:
        print(f"❌ tweepy: {e}")
        return False
    
    try:
        import openai
        print("✅ openai")
    except ImportError as e:
        print(f"❌ openai: {e}")
        return False
    
    try:
        import websocket
        print("✅ websocket-client")
    except ImportError as e:
        print(f"❌ websocket-client: {e}")
        return False
    
    try:
        import schedule
        print("✅ schedule")
    except ImportError as e:
        print(f"❌ schedule: {e}")
        return False
    
    try:
        import colorama
        print("✅ colorama")
    except ImportError as e:
        print(f"❌ colorama: {e}")
        return False
    
    try:
        import pandas
        print("✅ pandas")
    except ImportError as e:
        print(f"❌ pandas: {e}")
        return False
    
    try:
        import numpy
        print("✅ numpy")
    except ImportError as e:
        print(f"❌ numpy: {e}")
        return False
    
    return True

def test_config():
    """Test configuration loading"""
    print("\nTesting configuration...")
    
    load_dotenv()
    
    # Test if .env file exists
    if not os.path.exists('.env'):
        print("❌ .env file not found")
        return False
    print("✅ .env file exists")
    
    # Test API keys
    api_keys = {
        'OPENAI_API_KEY': os.getenv('OPENAI_API_KEY'),
        'REDDIT_CLIENT_ID': os.getenv('REDDIT_CLIENT_ID'),
        'REDDIT_CLIENT_SECRET': os.getenv('REDDIT_CLIENT_SECRET'),
        'TWITTER_BEARER_TOKEN': os.getenv('TWITTER_BEARER_TOKEN')
    }
    
    missing_keys = []
    for key, value in api_keys.items():
        if not value or value == f'your_{key.lower()}_here':
            missing_keys.append(key)
        else:
            print(f"✅ {key} configured")
    
    if missing_keys:
        print(f"⚠️  Missing API keys: {', '.join(missing_keys)}")
        print("   Please update your .env file with actual API keys")
    
    return len(missing_keys) == 0

def test_modules():
    """Test if custom modules can be imported"""
    print("\nTesting custom modules...")
    
    try:
        from config import Config
        print("✅ config module")
    except ImportError as e:
        print(f"❌ config module: {e}")
        return False
    
    try:
        from binance_client import BinanceClient
        print("✅ binance_client module")
    except ImportError as e:
        print(f"❌ binance_client module: {e}")
        return False
    
    try:
        from reddit_client import RedditClient
        print("✅ reddit_client module")
    except ImportError as e:
        print(f"❌ reddit_client module: {e}")
        return False
    
    try:
        from twitter_client import TwitterClient
        print("✅ twitter_client module")
    except ImportError as e:
        print(f"❌ twitter_client module: {e}")
        return False
    
    try:
        from openai_client import OpenAIClient
        print("✅ openai_client module")
    except ImportError as e:
        print(f"❌ openai_client module: {e}")
        return False
    
    try:
        from price_alert_system import PriceAlertSystem
        print("✅ price_alert_system module")
    except ImportError as e:
        print(f"❌ price_alert_system module: {e}")
        return False
    
    try:
        from notification_system import NotificationSystem
        print("✅ notification_system module")
    except ImportError as e:
        print(f"❌ notification_system module: {e}")
        return False
    
    return True

def test_basic_functionality():
    """Test basic functionality without API calls"""
    print("\nTesting basic functionality...")
    
    try:
        from notification_system import NotificationSystem
        notifier = NotificationSystem()
        notifier.info("Test notification")
        print("✅ Notification system working")
    except Exception as e:
        print(f"❌ Notification system error: {e}")
        return False
    
    try:
        from config import Config
        config = Config()
        print(f"✅ Configuration loaded - monitoring {config.HAWK_TUAH_SYMBOL}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False
    
    return True

def main():
    """Main test function"""
    print("🧪 Testing Crypto Assistant Setup")
    print("=" * 50)
    
    all_tests_passed = True
    
    # Test imports
    if not test_imports():
        all_tests_passed = False
    
    # Test configuration
    if not test_config():
        all_tests_passed = False
    
    # Test custom modules
    if not test_modules():
        all_tests_passed = False
    
    # Test basic functionality
    if not test_basic_functionality():
        all_tests_passed = False
    
    print("\n" + "=" * 50)
    if all_tests_passed:
        print("🎉 All tests passed! The setup is ready.")
        print("You can now run: python crypto_assistant.py")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        print("Run 'python setup.py' to fix common issues.")
    
    return all_tests_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
