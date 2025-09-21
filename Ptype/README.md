# Real-time AI Trading Assistant

A comprehensive cryptocurrency trading assistant that monitors real-time data from social media platforms and provides AI-powered insights. The system tracks price movements, analyzes sentiment from Reddit and Twitter, and sends alerts when specific conditions are met.

## Features

- 🔴 **Real-time Price Monitoring**: Tracks cryptocurrency prices using Binance API
- 🚨 **Price Alerts**: Notifies when Hawk Tuah meme coin increases by more than 3%
- 📱 **Social Media Sentiment**: Analyzes sentiment from r/CryptoCurrency, r/Bitcoin, and Twitter
- 🤖 **AI Insights**: Uses OpenAI's GPT-3.5-turbo to generate actionable trading insights
- 📊 **Data Collection**: Continuously collects and processes data from multiple sources
- 🔔 **Notification System**: Real-time alerts and logging system

## Supported Data Sources

- **Binance API**: Real-time cryptocurrency prices and 24h data
- **Reddit API**: Posts and comments from r/CryptoCurrency and r/Bitcoin
- **Twitter API**: Crypto-related tweets and sentiment analysis
- **OpenAI API**: AI-powered insights and analysis

## Installation

### Prerequisites

- Python 3.8 or higher
- API keys for OpenAI, Reddit, and Twitter

### Quick Setup

1. **Clone or download the project files**

2. **Run the setup script**:
   ```bash
   python setup.py
   ```

3. **Configure API keys**:
   - Copy `env_example.txt` to `.env`
   - Fill in your API keys:
     ```
     OPENAI_API_KEY=your_openai_api_key_here
     REDDIT_CLIENT_ID=your_reddit_client_id
     REDDIT_CLIENT_SECRET=your_reddit_client_secret
     REDDIT_USER_AGENT=CryptoAssistant/1.0
     TWITTER_BEARER_TOKEN=your_twitter_bearer_token
     ```

### Manual Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Create necessary directories**:
   ```bash
   mkdir logs data exports
   ```

3. **Configure environment variables** (see above)

## Getting API Keys

### OpenAI API Key
1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Create an account or sign in
3. Generate a new API key
4. Copy the key to your `.env` file

### Reddit API Credentials
1. Go to [Reddit App Preferences](https://www.reddit.com/prefs/apps)
2. Click "Create App" or "Create Another App"
3. Choose "script" as the app type
4. Note down the client ID and secret
5. Add them to your `.env` file

### Twitter API Bearer Token
1. Go to [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard)
2. Create a new project or use existing one
3. Generate a Bearer Token
4. Copy the token to your `.env` file

## Usage

### Basic Usage

Run the assistant:
```bash
python crypto_assistant.py
```

The assistant will:
- Start monitoring cryptocurrency prices
- Collect data from Reddit and Twitter
- Generate AI insights every 5 minutes
- Send alerts when Hawk Tuah increases by 3%+
- Display real-time information in the console

### Features in Action

#### Price Monitoring
- Real-time price tracking for multiple cryptocurrencies
- WebSocket connection to Binance for live updates
- Automatic reconnection on connection loss

#### Social Media Analysis
- **Reddit**: Analyzes posts and comments from crypto subreddits
- **Twitter**: Monitors crypto-related tweets and hashtags
- **Sentiment Scoring**: Calculates sentiment scores based on engagement metrics

#### AI Insights
- Generates insights every 5 minutes based on collected data
- Provides market analysis and trading recommendations
- Creates hourly market summaries
- Analyzes price alerts with context

#### Alert System
- Price alerts for Hawk Tuah meme coin (3% increase threshold)
- Console notifications with color coding
- Log file storage for all events
- AI-powered analysis of price movements

## Configuration

### Price Alert Settings
Edit `config.py` to modify:
- `HAWK_TUAH_SYMBOL`: Symbol for the meme coin (default: 'HAWK')
- `PRICE_ALERT_THRESHOLD`: Alert threshold (default: 0.03 for 3%)
- `PRICE_CHECK_INTERVAL`: Price check frequency in seconds

### Data Collection Settings
- `NOTIFICATION_INTERVAL`: Data collection frequency (default: 60 seconds)
- `REDDIT_SUBREDDITS`: Subreddits to monitor
- `TWITTER_CRYPTO_KEYWORDS`: Keywords to search for on Twitter

### OpenAI Settings
- `OPENAI_MODEL`: Model to use (default: 'gpt-3.5-turbo')
- `MAX_TOKENS`: Maximum tokens for responses

## File Structure

```
├── crypto_assistant.py      # Main application
├── config.py                # Configuration settings
├── binance_client.py        # Binance API integration
├── reddit_client.py         # Reddit API integration
├── twitter_client.py        # Twitter API integration
├── openai_client.py         # OpenAI API integration
├── price_alert_system.py    # Price monitoring and alerts
├── notification_system.py   # Notification and logging
├── setup.py                 # Setup script
├── requirements.txt         # Python dependencies
├── env_example.txt          # Environment variables template
└── README.md               # This file
```

## Logging and Monitoring

### Console Output
- Color-coded messages for different event types
- Real-time status updates
- AI insights displayed prominently

### Log Files
- `crypto_assistant.log`: Detailed log of all events
- JSON format for easy parsing
- Automatic log rotation

### Data Export
- Export notifications to JSON files
- Historical data storage
- Statistics and analytics

## Troubleshooting

### Common Issues

1. **API Key Errors**
   - Verify all API keys are correct in `.env` file
   - Check if API keys have proper permissions
   - Ensure no extra spaces or quotes around keys

2. **Connection Issues**
   - Check internet connection
   - Verify API endpoints are accessible
   - Check for rate limiting

3. **Price Data Issues**
   - Verify symbol names are correct
   - Check if symbols are available on Binance
   - Ensure WebSocket connection is stable

4. **Social Media Data Issues**
   - Verify Reddit/Twitter API credentials
   - Check if subreddits exist and are accessible
   - Ensure API rate limits are not exceeded

### Debug Mode

Enable debug logging by modifying the notification system:
```python
# In notification_system.py, change log level to DEBUG
self.log_notification(message, "DEBUG", data)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational and personal use only. Please ensure compliance with all API terms of service and local regulations.

## Disclaimer

This software is for educational purposes only. Cryptocurrency trading involves significant risk. Always do your own research and consider consulting with a financial advisor before making investment decisions.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review API documentation
3. Check log files for error details
4. Create an issue with detailed information

---

**Happy Trading! 🚀📈**
