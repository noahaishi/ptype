import praw
import re
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import Config

class RedditClient:
    def __init__(self):
        self.reddit = praw.Reddit(
            client_id=Config.REDDIT_CLIENT_ID,
            client_secret=Config.REDDIT_CLIENT_SECRET,
            user_agent=Config.REDDIT_USER_AGENT
        )
        self.subreddits = Config.REDDIT_SUBREDDITS
        
    def get_recent_posts(self, subreddit_name: str, limit: int = 50, time_filter: str = 'day') -> List[Dict]:
        """Get recent posts from a subreddit"""
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []
            
            for submission in subreddit.hot(limit=limit):
                post_data = {
                    'id': submission.id,
                    'title': submission.title,
                    'selftext': submission.selftext,
                    'score': submission.score,
                    'upvote_ratio': submission.upvote_ratio,
                    'num_comments': submission.num_comments,
                    'created_utc': datetime.fromtimestamp(submission.created_utc),
                    'url': submission.url,
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'subreddit': subreddit_name
                }
                posts.append(post_data)
            
            return posts
        except Exception as e:
            print(f"Error fetching posts from r/{subreddit_name}: {e}")
            return []
    
    def get_recent_comments(self, subreddit_name: str, limit: int = 100) -> List[Dict]:
        """Get recent comments from a subreddit"""
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            comments = []
            
            for comment in subreddit.comments(limit=limit):
                if hasattr(comment, 'body') and comment.body != '[deleted]':
                    comment_data = {
                        'id': comment.id,
                        'body': comment.body,
                        'score': comment.score,
                        'created_utc': datetime.fromtimestamp(comment.created_utc),
                        'author': str(comment.author) if comment.author else '[deleted]',
                        'subreddit': subreddit_name,
                        'parent_id': comment.parent_id
                    }
                    comments.append(comment_data)
            
            return comments
        except Exception as e:
            print(f"Error fetching comments from r/{subreddit_name}: {e}")
            return []
    
    def search_crypto_posts(self, subreddit_name: str, keywords: List[str], limit: int = 50) -> List[Dict]:
        """Search for posts containing crypto-related keywords"""
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []
            
            # Create search query
            query = ' OR '.join(keywords)
            
            for submission in subreddit.search(query, limit=limit, time_filter='day'):
                post_data = {
                    'id': submission.id,
                    'title': submission.title,
                    'selftext': submission.selftext,
                    'score': submission.score,
                    'upvote_ratio': submission.upvote_ratio,
                    'num_comments': submission.num_comments,
                    'created_utc': datetime.fromtimestamp(submission.created_utc),
                    'url': submission.url,
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'subreddit': subreddit_name,
                    'matched_keywords': self._extract_keywords(submission.title + ' ' + submission.selftext, keywords)
                }
                posts.append(post_data)
            
            return posts
        except Exception as e:
            print(f"Error searching posts in r/{subreddit_name}: {e}")
            return []
    
    def _extract_keywords(self, text: str, keywords: List[str]) -> List[str]:
        """Extract which keywords were found in the text"""
        found_keywords = []
        text_lower = text.lower()
        for keyword in keywords:
            if keyword.lower() in text_lower:
                found_keywords.append(keyword)
        return found_keywords
    
    def get_sentiment_data(self, time_hours: int = 24) -> Dict:
        """Get sentiment data from all configured subreddits"""
        sentiment_data = {
            'timestamp': datetime.now(),
            'subreddits': {},
            'total_posts': 0,
            'total_comments': 0,
            'crypto_keywords': Config.TWITTER_CRYPTO_KEYWORDS
        }
        
        for subreddit_name in self.subreddits:
            print(f"Fetching data from r/{subreddit_name}...")
            
            # Get recent posts
            posts = self.get_recent_posts(subreddit_name, limit=50)
            
            # Get recent comments
            comments = self.get_recent_comments(subreddit_name, limit=100)
            
            # Search for crypto-related posts
            crypto_posts = self.search_crypto_posts(subreddit_name, Config.TWITTER_CRYPTO_KEYWORDS, limit=30)
            
            subreddit_data = {
                'posts': posts,
                'comments': comments,
                'crypto_posts': crypto_posts,
                'post_count': len(posts),
                'comment_count': len(comments),
                'crypto_post_count': len(crypto_posts)
            }
            
            sentiment_data['subreddits'][subreddit_name] = subreddit_data
            sentiment_data['total_posts'] += len(posts)
            sentiment_data['total_comments'] += len(comments)
        
        return sentiment_data
    
    def calculate_sentiment_score(self, posts: List[Dict], comments: List[Dict]) -> Dict:
        """Calculate a basic sentiment score based on upvotes and downvotes"""
        total_score = 0
        total_items = 0
        
        # Analyze posts
        for post in posts:
            if post['score'] is not None:
                total_score += post['score']
                total_items += 1
        
        # Analyze comments
        for comment in comments:
            if comment['score'] is not None:
                total_score += comment['score']
                total_items += 1
        
        if total_items == 0:
            return {'sentiment_score': 0, 'total_items': 0, 'average_score': 0}
        
        average_score = total_score / total_items
        
        # Normalize sentiment score (-1 to 1)
        # This is a simple approach - in production, you'd want more sophisticated sentiment analysis
        if average_score > 10:
            sentiment_score = 1.0
        elif average_score > 5:
            sentiment_score = 0.5
        elif average_score > 0:
            sentiment_score = 0.2
        elif average_score > -5:
            sentiment_score = -0.2
        elif average_score > -10:
            sentiment_score = -0.5
        else:
            sentiment_score = -1.0
        
        return {
            'sentiment_score': sentiment_score,
            'total_items': total_items,
            'average_score': average_score
        }
