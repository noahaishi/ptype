import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Keys
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    REDDIT_CLIENT_ID = os.getenv('REDDIT_CLIENT_ID')
    REDDIT_CLIENT_SECRET = os.getenv('REDDIT_CLIENT_SECRET')
    REDDIT_USER_AGENT = os.getenv('REDDIT_USER_AGENT', 'CryptoAssistant/1.0')
    TWITTER_BEARER_TOKEN = os.getenv('TWITTER_BEARER_TOKEN')
    
    # Binance API (no key needed for public data)
    BINANCE_BASE_URL = 'https://api.binance.com/api/v3'
    BINANCE_WS_URL = 'wss://stream.binance.com:9443/ws/'
    
    # Reddit Configuration
    REDDIT_SUBREDDITS = ['CryptoCurrency', 'Bitcoin']
    
    # Twitter Configuration
    TWITTER_CRYPTO_KEYWORDS = [
        'bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'cryptocurrency',
        'hawk tuah', 'meme coin', 'altcoin', 'defi', 'nft'
    ]
    
    # Price Alert Configuration
    HAWK_TUAH_SYMBOL = 'HAWK'  # This might need to be adjusted based on actual symbol
    PRICE_ALERT_THRESHOLD = 0.03  # 3% increase
    
    # Notification Configuration
    NOTIFICATION_INTERVAL = 60  # seconds
    PRICE_CHECK_INTERVAL = 30  # seconds
    
    # OpenAI Configuration
    # Prefer a stronger default if available; can be overridden via env
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
    # Allow longer answers where needed
    MAX_TOKENS = int(os.getenv('OPENAI_MAX_TOKENS', '1200'))

    # Ollama (local LLM) Configuration
    OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')
    OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.1:8b')

    # Gemini Configuration
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-pro')

    # CoinGecko Configuration
    COINGECKO_BASE_URL = os.getenv('COINGECKO_BASE_URL', 'https://api.coingecko.com/api/v3')

    # Moralis Configuration
    MORALIS_API_KEY = os.getenv('MORALIS_API_KEY')
    MORALIS_BASE_URL = os.getenv('MORALIS_BASE_URL', 'https://deep-index.moralis.io/api/v2')