import openai
import re
from typing import Dict, List, Optional, Any
import time
from config import Config

class OpenAIClient:
    def __init__(self):
        openai.api_key = Config.OPENAI_API_KEY
        self.model = Config.OPENAI_MODEL
        self.max_tokens = Config.MAX_TOKENS
        # Retry configuration
        self.max_retries = 3
        self.base_backoff_seconds = 1.0
        
        # Keyword categories for intelligent responses
        self.keyword_categories = {
            'price': {
                'keywords': ['price', 'cost', 'value', 'worth', 'expensive', 'cheap', 'dollar', 'usd', 'btc', 'eth', 'ltc', 'litecoin', 'bnb', 'binance', 'sol', 'solana', 'ada', 'cardano', 'dot', 'polkadot', 'avax', 'avalanche', 'matic', 'polygon', 'link', 'chainlink', 'uni', 'uniswap', 'atom', 'cosmos', 'near', 'algo', 'algorand', 'hawk tuah'],
                'response_template': "Analyzing current price action and potential scenarios:"
            },
            'sentiment': {
                'keywords': ['sentiment', 'feeling', 'mood', 'opinion', 'bullish', 'bearish', 'optimistic', 'pessimistic', 'fear', 'greed'],
                'response_template': "Evaluating market sentiment and its implications for price action:"
            },
            'trading': {
                'keywords': ['trade', 'buy', 'sell', 'hold', 'invest', 'portfolio', 'strategy', 'signal', 'entry', 'exit'],
                'response_template': "Strategic trading analysis with scenario-based outcomes:"
            },
            'market': {
                'keywords': ['market', 'trend', 'movement', 'volatility', 'volume', 'liquidity', 'support', 'resistance'],
                'response_template': "Market structure analysis with probability assessments:"
            },
            'indicators': {
                'keywords': ['rsi', 'macd', 'bollinger', 'bollinger bands', 'oversold', 'overbought', 'fibonacci', 'fib', 'ema', 'sma', 'ma', 'moving average'],
                'response_template': "Technical analysis with indicator-based scenario probabilities:"
            },
            'meme_coins': {
                'keywords': ['meme', 'hawk tuah', 'dogecoin', 'shiba', 'pepe', 'meme coin', 'altcoin'],
                'response_template': "Meme coin analysis with volatility and sentiment scenarios:"
            },
            'news': {
                'keywords': ['news', 'update', 'announcement', 'event', 'happening', 'recent', 'latest'],
                'response_template': "News impact analysis with expected market reactions:"
            }
        }
        
        # The signature quote to add to all responses
        self.signature_quote = "Never get too greedy, the moment you do that you've lost your advantage. - Avi"
        
    def _rephrase_prompt(self, prompt: str) -> str:
        """Rephrase the user's query into a clear, specific instruction for analysis.
        - Normalize coin names to tickers when obvious (keep user wording otherwise)
        - Make intent explicit (price/sentiment/trading/indicator/news/summary)
        - Ask for only requested items; avoid unrelated coins
        - Keep it to one or two sentences
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You rewrite user crypto questions into a concise, explicit analysis request. "
                        "Clarify the intent by looking for ACTION keywords. Map them as follows: "
                        "(1) buy/sell/hold -> trading sentiment; (2) price/worth/value -> price lookup; "
                        "(3) volume/mkt cap/liquidity -> market data; (4) news/trend/sentiment -> news/sentiment; "
                        "(5) RSI/MACD/oversold/overbought -> technical indicators. "
                        "If no coin is mentioned, ask for clarification instead of assuming. "
                        "Clarify the intent (price, trading advice, indicators like RSI/MACD, market summary, news/sentiment, watchlist, portfolio). "
                        "Map common coin names to their symbols where obvious (bitcoin->BTC, ethereum->ETH, litecoin->LTC, solana->SOL, avalanche->AVAX, binance->BNB). "
                        "If the user mentions a coin, include ONLY that coin. If no coin mentioned, avoid adding any. "
                        "Keep the rewrite short (<=2 sentences). Do NOT answer the question, just restate it clearly."
                        "\n\nExamples:\n"
                        "User: 'yo what eth sayin rn??' -> intent: price lookup for ETH\n"
                        "User: 'should i hold btc?' -> intent: trading sentiment for BTC (hold)\n"
                        "User: 'what abt volume doge?' -> intent: volume for DOGE\n"
                        "User: 'is it good?' -> ask for clarification (which coin and action)\n"
                    )
                },
                {
                    "role": "user",
                    "content": f"User query: {prompt}\nRewrite:" 
                }
            ]
            resp = self._chat_with_retries(
                messages=messages,
                model=self.model,
                max_tokens=min(120, self.max_tokens//4),
                temperature=0.2
            )
            return (resp.choices[0].message.content or '').strip() or prompt
        except Exception:
            return prompt
    
    def detect_keywords(self, prompt: str) -> List[str]:
        """Detect relevant keyword categories in the prompt"""
        prompt_lower = prompt.lower()
        detected_categories = []
        
        for category, config in self.keyword_categories.items():
            for keyword in config['keywords']:
                if keyword in prompt_lower:
                    detected_categories.append(category)
                    break
        
        return detected_categories
    
    def generate_intelligent_response(self, prompt: str, data: Dict = None, history: Optional[List[Dict[str, str]]] = None) -> str:
        """Generate an intelligent response based on detected keywords"""
        clarified = self._rephrase_prompt(prompt)
        detected_categories = self.detect_keywords(clarified)
        
        if not detected_categories:
            # If no keywords detected, provide a general crypto response
            return self._generate_general_response(clarified, data)
        
        # Use the most relevant category (first detected)
        primary_category = detected_categories[0]
        template = self.keyword_categories[primary_category]['response_template']
        
        # Generate context-aware response
        response = self._generate_contextual_response(clarified, template, data, detected_categories, history=history)
        
        # Always add the signature quote
        response += f"\n\n{self.signature_quote}"
        
        return response
    
    def _generate_general_response(self, prompt: str, data: Dict = None, history: Optional[List[Dict[str, str]]] = None) -> str:
        """Generate a general crypto response when no specific keywords are detected"""
        try:
            base_messages = [
                {
                    "role": "system",
                    "content": "You are an analytical cryptocurrency trading strategist. Provide subjective, logical analysis with specific scenarios and expected outcomes. Avoid obvious facts - instead give strategic insights with multiple potential scenarios. When analyzing trading decisions, provide:\n\n1. BULLISH SCENARIO: What could drive price up, probability assessment, and expected outcomes\n2. BEARISH SCENARIO: What could drive price down, probability assessment, and expected outcomes\n3. NEUTRAL SCENARIO: Sideways movement factors and implications\n4. STRATEGIC RECOMMENDATION: Based on risk/reward analysis\n\nAlways include specific price targets, timeframes, and risk factors. Be analytical, not generic."
                },
                {
                    "role": "user",
                    "content": f"Clarified user question: {prompt}\n\nProvide a helpful response about cryptocurrency markets and trading focused only on this request."
                }
            ]
            if history:
                messages = base_messages[:1] + history[-6:] + base_messages[1:]
            else:
                messages = base_messages
            response = self._chat_with_retries(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            return f"I understand you're asking about crypto, but I'm having trouble processing that right now. Here's what I can tell you about current market conditions: Crypto markets are dynamic and require careful analysis. Always do your own research before making any trading decisions.\n\n{self.signature_quote}"
    
    def _generate_contextual_response(self, prompt: str, template: str, data: Dict, categories: List[str], history: Optional[List[Dict[str, str]]] = None) -> str:
        """Generate a response based on detected categories and available data"""
        try:
            # Prepare context based on detected categories and what's actually requested
            context_parts = [template]
            
            if data:
                # Only include price data if specifically asking about prices
                if 'price' in categories and 'price_data' in data:
                    # Check if asking about specific coins - be much more precise
                    prompt_lower = prompt.lower()
                    requested_coins = self._extract_requested_coins(prompt_lower)
                    
                    if requested_coins:
                        # User is asking about specific coins, include only those
                        filtered_data = self._filter_price_data_for_coins(data['price_data'], requested_coins)
                        if filtered_data:
                            context_parts.append(self._format_price_context(filtered_data))
                    else:
                        # Only include Hawk Tuah data for general questions
                        hawk_tuah_data = {k: v for k, v in data['price_data'].items() if 'hawk' in k.lower() or 'tuah' in k.lower()}
                        if hawk_tuah_data:
                            context_parts.append(self._format_price_context(hawk_tuah_data))
                
                if 'sentiment' in categories:
                    sentiment_context = self._format_sentiment_context(data)
                    if sentiment_context:
                        context_parts.append(sentiment_context)
                
                if 'market' in categories:
                    market_context = self._format_market_context(data)
                    if market_context:
                        context_parts.append(market_context)
            
            context = "\n\n".join(context_parts)
            
            base_messages = [
                {
                    "role": "system",
                    "content": "You are an analytical cryptocurrency trading strategist. Provide subjective, logical analysis with specific scenarios and expected outcomes. Avoid obvious facts - instead give strategic insights with multiple potential scenarios. When analyzing trading decisions, provide:\n\n1. BULLISH SCENARIO: What could drive price up, probability assessment, and expected outcomes\n2. BEARISH SCENARIO: What could drive price down, probability assessment, and expected outcomes\n3. NEUTRAL SCENARIO: Sideways movement factors and implications\n4. STRATEGIC RECOMMENDATION: Based on risk/reward analysis\n\nAlways include specific price targets, timeframes, and risk factors. Be analytical, not generic. Focus ONLY on what the user is actually asking about."
                },
                {
                    "role": "user",
                    "content": f"User question: {prompt}\n\nContext: {context}\n\nProvide a comprehensive response addressing ONLY the user's specific question. Do not include information about other cryptocurrencies unless directly relevant."
                }
            ]
            if history:
                messages = base_messages[:1] + history[-6:] + base_messages[1:]
            else:
                messages = base_messages
            response = self._chat_with_retries(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content.strip()
            
            # Always add the signature quote
            ai_response += f"\n\n{self.signature_quote}"
            
            return ai_response
            
        except Exception as e:
            return f"{template} I'm experiencing some technical difficulties, but I can tell you that crypto markets require careful analysis and risk management. Always stay informed and never invest more than you can afford to lose.\n\n{self.signature_quote}"
    
    def _format_price_context(self, price_data: Dict) -> str:
        """Format price data for context with detailed stats"""
        context_lines = ["Current Price Data:"]
        
        # First show current prices
        for symbol, price_info in price_data.items():
            if not symbol.endswith('_24h'):
                if isinstance(price_info, dict):
                    context_lines.append(f"{symbol}: ${price_info.get('price', 'N/A')}")
                else:
                    context_lines.append(f"{symbol}: ${price_info}")
        
        # Then show 24h stats if available
        context_lines.append("\n24h Statistics:")
        for symbol, price_info in price_data.items():
            if symbol.endswith('_24h') and isinstance(price_info, dict):
                base_symbol = symbol.replace('_24h', '')
                context_lines.append(f"{base_symbol}:")
                context_lines.append(f"  Price: ${price_info.get('price', 'N/A')}")
                context_lines.append(f"  24h Change: {price_info.get('change_percent', 0):.2f}%")
                context_lines.append(f"  Volume: {price_info.get('volume', 0):,.0f}")
                context_lines.append(f"  High: ${price_info.get('high', 'N/A')}")
                context_lines.append(f"  Low: ${price_info.get('low', 'N/A')}")
        
        return "\n".join(context_lines)
    
    def _extract_requested_coins(self, prompt_lower: str) -> List[str]:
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
    
    def _filter_price_data_for_coins(self, price_data: Dict, requested_coins: List[str]) -> Dict:
        """Filter price data to only include requested coins"""
        filtered_data = {}
        
        for symbol in requested_coins:
            # Add current price data
            if symbol in price_data:
                filtered_data[symbol] = price_data[symbol]
            
            # Add 24h data
            symbol_24h = f"{symbol}_24h"
            if symbol_24h in price_data:
                filtered_data[symbol_24h] = price_data[symbol_24h]
        
        return filtered_data
    
    def _format_sentiment_context(self, data: Dict) -> str:
        """Format sentiment data for context"""
        context_lines = []
        
        if 'reddit_data' in data:
            reddit_data = data['reddit_data']
            context_lines.append("Reddit Sentiment:")
            for subreddit, sub_data in reddit_data.get('subreddits', {}).items():
                sentiment = sub_data.get('sentiment', {})
                context_lines.append(f"r/{subreddit}: {sentiment.get('sentiment_score', 0):.2f}")
        
        if 'twitter_data' in data:
            twitter_data = data['twitter_data']
            context_lines.append("Twitter Sentiment:")
            crypto_sentiment = twitter_data.get('crypto_sentiment', {})
            hawk_tuah_sentiment = twitter_data.get('hawk_tuah_sentiment', {})
            context_lines.append(f"General Crypto: {crypto_sentiment.get('sentiment_score', 0):.2f}")
            context_lines.append(f"Hawk Tuah: {hawk_tuah_sentiment.get('sentiment_score', 0):.2f}")
        
        return "\n".join(context_lines) if context_lines else ""
    
    def _format_market_context(self, data: Dict) -> str:
        """Format market data for context"""
        context_lines = ["Market Overview:"]
        
        if 'price_data' in data:
            price_data = data['price_data']
            for symbol, price_info in price_data.items():
                if symbol.endswith('_24h') and isinstance(price_info, dict):
                    symbol_name = symbol.replace('_24h', '')
                    change = price_info.get('change_percent', 0)
                    context_lines.append(f"{symbol_name} 24h change: {change:.2f}%")
        
        return "\n".join(context_lines)
    
    def generate_insight(self, data: Dict, history: Optional[List[Dict[str, str]]] = None) -> str:
        """Generate AI insight based on collected data"""
        try:
            # Prepare the prompt with all collected data
            prompt = self._prepare_insight_prompt(data)
            
            base_messages = [
                {
                    "role": "system",
                    "content": "You are a cryptocurrency trading assistant. Be concise and precise. If confident, give a direct answer. If not fully confident, state what you do know and ask for clarification. Analyze the provided social media data and market information to generate actionable insights. Focus on sentiment trends, price movements, and potential trading opportunities."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            messages = base_messages if not history else base_messages[:1] + history[-6:] + base_messages[1:]
            response = self._chat_with_retries(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=0.7
            )
            
            insight = response.choices[0].message.content.strip()
            
            # Add the signature quote to all insights
            insight += f"\n\n{self.signature_quote}"
            
            return insight
            
        except Exception as e:
            print(f"Error generating insight: {e}")
            return f"Error generating insight: {str(e)}\n\n{self.signature_quote}"
    
    def _prepare_insight_prompt(self, data: Dict) -> str:
        """Prepare a comprehensive prompt with all collected data"""
        prompt_parts = []
        
        # Add timestamp
        prompt_parts.append(f"Analysis Time: {data.get('timestamp', 'Unknown')}")
        prompt_parts.append("")
        
        # Add price data
        if 'price_data' in data:
            price_data = data['price_data']
            prompt_parts.append("=== PRICE DATA ===")
            for symbol, price_info in price_data.items():
                if isinstance(price_info, dict):
                    prompt_parts.append(f"{symbol}: ${price_info.get('price', 'N/A')} "
                                      f"({price_info.get('change_percent', 0):.2f}% change)")
                else:
                    prompt_parts.append(f"{symbol}: ${price_info}")
            prompt_parts.append("")
        
        # Add Reddit sentiment
        if 'reddit_data' in data:
            reddit_data = data['reddit_data']
            prompt_parts.append("=== REDDIT SENTIMENT ===")
            for subreddit, sub_data in reddit_data.get('subreddits', {}).items():
                sentiment = sub_data.get('sentiment', {})
                prompt_parts.append(f"r/{subreddit}: {sentiment.get('sentiment_score', 0):.2f} "
                                  f"({sub_data.get('crypto_post_count', 0)} crypto posts)")
            prompt_parts.append("")
        
        # Add Twitter sentiment
        if 'twitter_data' in data:
            twitter_data = data['twitter_data']
            prompt_parts.append("=== TWITTER SENTIMENT ===")
            crypto_sentiment = twitter_data.get('crypto_sentiment', {})
            hawk_tuah_sentiment = twitter_data.get('hawk_tuah_sentiment', {})
            
            prompt_parts.append(f"General Crypto: {crypto_sentiment.get('sentiment_score', 0):.2f} "
                              f"({crypto_sentiment.get('total_tweets', 0)} tweets)")
            prompt_parts.append(f"Hawk Tuah: {hawk_tuah_sentiment.get('sentiment_score', 0):.2f} "
                              f"({hawk_tuah_sentiment.get('total_tweets', 0)} tweets)")
            
            # Add trending hashtags
            trending = twitter_data.get('trending_hashtags', [])
            if trending:
                prompt_parts.append(f"Trending: {', '.join(trending[:10])}")
            prompt_parts.append("")
        
        # Add recent news/events
        if 'recent_events' in data:
            prompt_parts.append("=== RECENT EVENTS ===")
            for event in data['recent_events']:
                prompt_parts.append(f"- {event}")
            prompt_parts.append("")
        
        # Add specific analysis request
        prompt_parts.append("=== ANALYSIS REQUEST ===")
        prompt_parts.append("Based on the above data, provide:")
        prompt_parts.append("1. Overall market sentiment analysis")
        prompt_parts.append("2. Key trends and patterns")
        prompt_parts.append("3. Potential trading opportunities")
        prompt_parts.append("4. Risk factors to watch")
        prompt_parts.append("5. Specific insights about Hawk Tuah meme coin")
        prompt_parts.append("6. Recommended actions or alerts")
        
        return "\n".join(prompt_parts)
    
    def generate_price_alert_insight(self, symbol: str, old_price: float, new_price: float, 
                                   change_percent: float, additional_data: Dict = None, history: Optional[List[Dict[str, str]]] = None) -> str:
        """Generate insight for price alerts"""
        try:
            prompt = f"""
            PRICE ALERT: {symbol}
            Previous Price: ${old_price:.6f}
            Current Price: ${new_price:.6f}
            Change: {change_percent:.2f}%
            
            Additional Context:
            """
            
            if additional_data:
                if 'reddit_sentiment' in additional_data:
                    prompt += f"Reddit Sentiment: {additional_data['reddit_sentiment']:.2f}\n"
                if 'twitter_sentiment' in additional_data:
                    prompt += f"Twitter Sentiment: {additional_data['twitter_sentiment']:.2f}\n"
                if 'volume' in additional_data:
                    prompt += f"Volume: {additional_data['volume']}\n"
            
            prompt += """
            
            Please provide:
            1. Analysis of this price movement
            2. Potential reasons for the change
            3. Whether this is a buying or selling opportunity
            4. Risk assessment
            5. Next steps to monitor
            """
            
            base_messages = [
                {
                    "role": "system",
                    "content": "You are a cryptocurrency trading assistant. Be concise and precise. If confident, give a direct answer. If not fully confident, state what you do know and ask for clarification. Analyze price alerts and provide actionable insights."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            messages = base_messages if not history else base_messages[:1] + history[-6:] + base_messages[1:]
            response = self._chat_with_retries(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=0.7
            )
            
            insight = response.choices[0].message.content.strip()
            
            # Add the signature quote to price alert insights
            insight += f"\n\n{self.signature_quote}"
            
            return insight
            
        except Exception as e:
            print(f"Error generating price alert insight: {e}")
            return f"Price alert for {symbol}: {change_percent:.2f}% change. Error generating detailed analysis: {str(e)}\n\n{self.signature_quote}"
    
    def generate_market_summary(self, data: Dict, history: Optional[List[Dict[str, str]]] = None) -> str:
        """Generate a comprehensive market summary"""
        try:
            prompt = f"""
            Generate a comprehensive cryptocurrency market summary based on the following data:
            
            {self._prepare_insight_prompt(data)}
            
            Please provide:
            1. Executive summary of current market conditions
            2. Top 3 most important trends
            3. Key opportunities and risks
            4. Specific insights about meme coins and Hawk Tuah
            5. Recommended monitoring priorities
            """
            
            base_messages = [
                {
                    "role": "system",
                    "content": "You are a senior cryptocurrency analyst. Be concise and precise. If confident, give a direct answer. If not fully confident, state what you do know and ask for clarification. Provide comprehensive market analysis and insights. Be professional and data-driven."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            messages = base_messages if not history else base_messages[:1] + history[-6:] + base_messages[1:]
            response = self._chat_with_retries(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens * 2,  # Allow more tokens for comprehensive summary
                temperature=0.6
            )
            
            summary = response.choices[0].message.content.strip()
            
            # Add the signature quote to market summaries
            summary += f"\n\n{self.signature_quote}"
            
            return summary
            
        except Exception as e:
            print(f"Error generating market summary: {e}")
            return f"Error generating market summary: {str(e)}\n\n{self.signature_quote}"

    def _chat_with_retries(self, *, messages: List[Dict[str, Any]], model: Optional[str] = None, max_tokens: Optional[int] = None, temperature: float = 0.7) -> Any:
        """Wrapper around openai.chat.completions.create with retries and backoff."""
        attempt = 0
        last_error = None
        while attempt < self.max_retries:
            try:
                return openai.chat.completions.create(
                    model=model or self.model,
                    messages=messages,
                    max_tokens=max_tokens or self.max_tokens,
                    temperature=temperature
                )
            except Exception as e:
                last_error = e
                attempt += 1
                if attempt >= self.max_retries:
                    break
                sleep_seconds = self.base_backoff_seconds * (2 ** (attempt - 1))
                time.sleep(sleep_seconds)
        raise last_error or RuntimeError("Unknown OpenAI error")
