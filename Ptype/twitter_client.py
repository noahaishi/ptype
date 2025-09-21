import tweepy
import re
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import Config

class TwitterClient:
    def __init__(self):
        self.client = tweepy.Client(bearer_token=Config.TWITTER_BEARER_TOKEN)
        self.keywords = Config.TWITTER_CRYPTO_KEYWORDS
        
    def search_tweets(self, query: str, max_results: int = 100, time_filter: str = 'day') -> List[Dict]:
        """Search for tweets with given query"""
        try:
            # Add time filter to query
            if time_filter == 'day':
                query += ' -is:retweet lang:en'
            elif time_filter == 'hour':
                query += ' -is:retweet lang:en'
            
            tweets = tweepy.Paginator(
                self.client.search_recent_tweets,
                query=query,
                max_results=min(max_results, 100),
                tweet_fields=['created_at', 'public_metrics', 'author_id', 'context_annotations']
            ).flatten(limit=max_results)
            
            tweet_data = []
            for tweet in tweets:
                tweet_info = {
                    'id': tweet.id,
                    'text': tweet.text,
                    'created_at': tweet.created_at,
                    'author_id': tweet.author_id,
                    'retweet_count': tweet.public_metrics['retweet_count'],
                    'like_count': tweet.public_metrics['like_count'],
                    'reply_count': tweet.public_metrics['reply_count'],
                    'quote_count': tweet.public_metrics['quote_count'],
                    'impression_count': tweet.public_metrics.get('impression_count', 0),
                    'engagement_rate': self._calculate_engagement_rate(tweet.public_metrics)
                }
                tweet_data.append(tweet_info)
            
            return tweet_data
        except Exception as e:
            print(f"Error searching tweets: {e}")
            return []
    
    def get_crypto_tweets(self, max_results: int = 200) -> List[Dict]:
        """Get crypto-related tweets"""
        all_tweets = []
        
        # Search for each keyword
        for keyword in self.keywords:
            query = f"{keyword} crypto OR cryptocurrency"
            tweets = self.search_tweets(query, max_results=max_results // len(self.keywords))
            all_tweets.extend(tweets)
        
        # Remove duplicates based on tweet ID
        unique_tweets = {tweet['id']: tweet for tweet in all_tweets}.values()
        return list(unique_tweets)
    
    def get_hawk_tuah_tweets(self, max_results: int = 50) -> List[Dict]:
        """Get tweets specifically about Hawk Tuah meme coin"""
        query = "hawk tuah meme coin OR hawk tuah crypto"
        return self.search_tweets(query, max_results=max_results)
    
    def _calculate_engagement_rate(self, metrics: Dict) -> float:
        """Calculate engagement rate for a tweet"""
        total_engagement = (
            metrics['retweet_count'] + 
            metrics['like_count'] + 
            metrics['reply_count'] + 
            metrics['quote_count']
        )
        
        impression_count = metrics.get('impression_count', 0)
        if impression_count > 0:
            return total_engagement / impression_count
        else:
            # If no impression data, use a rough estimate based on followers
            return total_engagement / 1000  # Rough estimate
    
    def analyze_tweet_sentiment(self, tweets: List[Dict]) -> Dict:
        """Analyze sentiment of tweets based on engagement metrics"""
        if not tweets:
            return {'sentiment_score': 0, 'total_tweets': 0, 'average_engagement': 0}
        
        total_engagement = 0
        total_tweets = len(tweets)
        
        for tweet in tweets:
            engagement = (
                tweet['like_count'] + 
                tweet['retweet_count'] + 
                tweet['reply_count'] + 
                tweet['quote_count']
            )
            total_engagement += engagement
        
        average_engagement = total_engagement / total_tweets
        
        # Calculate sentiment based on engagement and like/retweet ratio
        positive_tweets = 0
        for tweet in tweets:
            like_ratio = tweet['like_count'] / max(tweet['retweet_count'], 1)
            if like_ratio > 2:  # More likes than retweets suggests positive sentiment
                positive_tweets += 1
        
        sentiment_ratio = positive_tweets / total_tweets
        
        # Combine engagement and sentiment ratio
        if average_engagement > 100 and sentiment_ratio > 0.6:
            sentiment_score = 1.0
        elif average_engagement > 50 and sentiment_ratio > 0.5:
            sentiment_score = 0.5
        elif average_engagement > 10 and sentiment_ratio > 0.4:
            sentiment_score = 0.2
        elif average_engagement > 5 and sentiment_ratio > 0.3:
            sentiment_score = -0.2
        else:
            sentiment_score = -0.5
        
        return {
            'sentiment_score': sentiment_score,
            'total_tweets': total_tweets,
            'average_engagement': average_engagement,
            'positive_tweet_ratio': sentiment_ratio
        }
    
    def get_trending_crypto_hashtags(self, max_results: int = 50) -> List[str]:
        """Get trending crypto-related hashtags"""
        try:
            # This is a simplified approach - Twitter API v2 doesn't have direct trending hashtags
            # We'll search for popular crypto tweets and extract hashtags
            tweets = self.get_crypto_tweets(max_results=max_results)
            hashtags = []
            
            for tweet in tweets:
                # Extract hashtags from tweet text
                hashtag_matches = re.findall(r'#\w+', tweet['text'])
                hashtags.extend([tag.lower() for tag in hashtag_matches])
            
            # Count frequency of hashtags
            hashtag_count = {}
            for tag in hashtags:
                hashtag_count[tag] = hashtag_count.get(tag, 0) + 1
            
            # Sort by frequency and return top hashtags
            sorted_hashtags = sorted(hashtag_count.items(), key=lambda x: x[1], reverse=True)
            return [tag for tag, count in sorted_hashtags[:20]]
            
        except Exception as e:
            print(f"Error getting trending hashtags: {e}")
            return []
    
    def get_sentiment_data(self, time_hours: int = 24) -> Dict:
        """Get comprehensive sentiment data from Twitter"""
        print("Fetching Twitter sentiment data...")
        
        # Get general crypto tweets
        crypto_tweets = self.get_crypto_tweets(max_results=100)
        
        # Get Hawk Tuah specific tweets
        hawk_tuah_tweets = self.get_hawk_tuah_tweets(max_results=50)
        
        # Analyze sentiment
        crypto_sentiment = self.analyze_tweet_sentiment(crypto_tweets)
        hawk_tuah_sentiment = self.analyze_tweet_sentiment(hawk_tuah_tweets)
        
        # Get trending hashtags
        trending_hashtags = self.get_trending_crypto_hashtags(max_results=50)
        
        return {
            'timestamp': datetime.now(),
            'crypto_tweets': crypto_tweets,
            'hawk_tuah_tweets': hawk_tuah_tweets,
            'crypto_sentiment': crypto_sentiment,
            'hawk_tuah_sentiment': hawk_tuah_sentiment,
            'trending_hashtags': trending_hashtags,
            'total_crypto_tweets': len(crypto_tweets),
            'total_hawk_tuah_tweets': len(hawk_tuah_tweets)
        }
