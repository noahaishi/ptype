import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from colorama import init, Fore, Back, Style

# Initialize colorama for colored console output
init(autoreset=True)

class NotificationSystem:
    def __init__(self, log_file: str = "crypto_assistant.log"):
        self.log_file = log_file
        self.notifications = []
        self.max_notifications = 1000  # Keep last 1000 notifications in memory
        
    def log_notification(self, message: str, level: str = "INFO", data: Dict = None):
        """Log a notification to console and file"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Create notification object
        notification = {
            'timestamp': timestamp,
            'level': level,
            'message': message,
            'data': data or {}
        }
        
        # Add to memory
        self.notifications.append(notification)
        if len(self.notifications) > self.max_notifications:
            self.notifications = self.notifications[-self.max_notifications:]
        
        # Console output with colors
        self._print_colored_message(level, message, timestamp)
        
        # File logging
        self._log_to_file(notification)
    
    def _print_colored_message(self, level: str, message: str, timestamp: str):
        """Print colored message to console"""
        if level == "ALERT":
            print(f"{Fore.RED}{Back.YELLOW}🚨 ALERT {Style.RESET_ALL} [{timestamp}] {message}")
        elif level == "ERROR":
            print(f"{Fore.RED}❌ ERROR {Style.RESET_ALL} [{timestamp}] {message}")
        elif level == "WARNING":
            print(f"{Fore.YELLOW}⚠️  WARNING {Style.RESET_ALL} [{timestamp}] {message}")
        elif level == "SUCCESS":
            print(f"{Fore.GREEN}✅ SUCCESS {Style.RESET_ALL} [{timestamp}] {message}")
        elif level == "INFO":
            print(f"{Fore.CYAN}ℹ️  INFO {Style.RESET_ALL} [{timestamp}] {message}")
        else:
            print(f"[{timestamp}] {message}")
    
    def _log_to_file(self, notification: Dict):
        """Log notification to file"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(notification) + '\n')
        except Exception as e:
            print(f"Error writing to log file: {e}")
    
    def alert(self, message: str, data: Dict = None):
        """Send an alert notification"""
        self.log_notification(message, "ALERT", data)
    
    def error(self, message: str, data: Dict = None):
        """Send an error notification"""
        self.log_notification(message, "ERROR", data)
    
    def warning(self, message: str, data: Dict = None):
        """Send a warning notification"""
        self.log_notification(message, "WARNING", data)
    
    def success(self, message: str, data: Dict = None):
        """Send a success notification"""
        self.log_notification(message, "SUCCESS", data)
    
    def info(self, message: str, data: Dict = None):
        """Send an info notification"""
        self.log_notification(message, "INFO", data)
    
    def price_alert(self, symbol: str, old_price: float, new_price: float, 
                   change_percent: float, ai_insight: str = None):
        """Send a price alert notification"""
        message = f"Price Alert: {symbol} increased by {change_percent:.2f}%"
        data = {
            'type': 'price_alert',
            'symbol': symbol,
            'old_price': old_price,
            'new_price': new_price,
            'change_percent': change_percent,
            'ai_insight': ai_insight
        }
        self.alert(message, data)
    
    def insight_generated(self, insight: str, data_source: str):
        """Send notification when AI insight is generated"""
        message = f"AI Insight Generated from {data_source}"
        data = {
            'type': 'insight',
            'insight': insight,
            'data_source': data_source
        }
        self.info(message, data)
    
    def data_collected(self, source: str, count: int, data_type: str):
        """Send notification when data is collected"""
        message = f"Collected {count} {data_type} from {source}"
        data = {
            'type': 'data_collection',
            'source': source,
            'count': count,
            'data_type': data_type
        }
        self.info(message, data)
    
    def system_status(self, status: str, details: Dict = None):
        """Send system status notification"""
        message = f"System Status: {status}"
        data = {
            'type': 'system_status',
            'status': status,
            'details': details or {}
        }
        self.info(message, data)
    
    def get_recent_notifications(self, count: int = 50) -> List[Dict]:
        """Get recent notifications"""
        return self.notifications[-count:] if self.notifications else []
    
    def get_notifications_by_level(self, level: str) -> List[Dict]:
        """Get notifications by level"""
        return [n for n in self.notifications if n['level'] == level]
    
    def get_notifications_by_type(self, notification_type: str) -> List[Dict]:
        """Get notifications by type"""
        return [n for n in self.notifications if n.get('data', {}).get('type') == notification_type]
    
    def clear_notifications(self):
        """Clear all notifications from memory"""
        self.notifications = []
        self.info("Cleared all notifications from memory")
    
    def export_notifications(self, filename: str = None) -> str:
        """Export notifications to a file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"notifications_export_{timestamp}.json"
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.notifications, f, indent=2, ensure_ascii=False)
            
            self.success(f"Exported {len(self.notifications)} notifications to {filename}")
            return filename
        except Exception as e:
            self.error(f"Failed to export notifications: {e}")
            return None
    
    def get_stats(self) -> Dict:
        """Get notification statistics"""
        if not self.notifications:
            return {
                'total_notifications': 0,
                'by_level': {},
                'by_type': {},
                'recent_activity': []
            }
        
        # Count by level
        by_level = {}
        for notification in self.notifications:
            level = notification['level']
            by_level[level] = by_level.get(level, 0) + 1
        
        # Count by type
        by_type = {}
        for notification in self.notifications:
            notification_type = notification.get('data', {}).get('type', 'unknown')
            by_type[notification_type] = by_type.get(notification_type, 0) + 1
        
        # Recent activity (last 10 notifications)
        recent_activity = self.notifications[-10:] if len(self.notifications) >= 10 else self.notifications
        
        return {
            'total_notifications': len(self.notifications),
            'by_level': by_level,
            'by_type': by_type,
            'recent_activity': recent_activity
        }
