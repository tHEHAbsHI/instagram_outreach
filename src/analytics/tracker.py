"""
Analytics Tracker for monitoring outreach performance and engagement metrics
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from loguru import logger


class AnalyticsTracker:
    """Track and analyze outreach performance metrics"""
    
    def __init__(self):
        self.metrics = {
            'total_leads_processed': 0,
            'total_messages_sent': 0,
            'total_messages_failed': 0,
            'total_responses_received': 0,
            'total_conversions': 0,
            'daily_stats': {},
            'hourly_stats': {},
            'user_engagement': {},
            'message_performance': {}
        }
    
    def track_lead_processed(self, lead_data: Dict[str, Any]) -> None:
        """
        Track when a lead is processed
        
        Args:
            lead_data: Lead processing data
        """
        self.metrics['total_leads_processed'] += 1
        
        # Track daily stats
        date_key = datetime.now().strftime('%Y-%m-%d')
        if date_key not in self.metrics['daily_stats']:
            self.metrics['daily_stats'][date_key] = {
                'leads_processed': 0,
                'messages_sent': 0,
                'messages_failed': 0,
                'responses_received': 0,
                'conversions': 0
            }
        
        self.metrics['daily_stats'][date_key]['leads_processed'] += 1
        
        logger.debug(f"Tracked lead processed: {lead_data.get('id', 'unknown')}")
    
    def track_message_sent(self, message_data: Dict[str, Any]) -> None:
        """
        Track when a message is sent
        
        Args:
            message_data: Message sending data
        """
        self.metrics['total_messages_sent'] += 1
        
        # Track daily stats
        date_key = datetime.now().strftime('%Y-%m-%d')
        if date_key not in self.metrics['daily_stats']:
            self.metrics['daily_stats'][date_key] = {
                'leads_processed': 0,
                'messages_sent': 0,
                'messages_failed': 0,
                'responses_received': 0,
                'conversions': 0
            }
        
        self.metrics['daily_stats'][date_key]['messages_sent'] += 1
        
        # Track hourly stats
        hour_key = datetime.now().strftime('%Y-%m-%d %H:00')
        if hour_key not in self.metrics['hourly_stats']:
            self.metrics['hourly_stats'][hour_key] = {
                'messages_sent': 0,
                'messages_failed': 0
            }
        
        self.metrics['hourly_stats'][hour_key]['messages_sent'] += 1
        
        # Track user engagement
        username = message_data.get('username')
        if username:
            if username not in self.metrics['user_engagement']:
                self.metrics['user_engagement'][username] = {
                    'messages_sent': 0,
                    'responses_received': 0,
                    'conversions': 0,
                    'first_contact': datetime.now(),
                    'last_contact': datetime.now()
                }
            
            self.metrics['user_engagement'][username]['messages_sent'] += 1
            self.metrics['user_engagement'][username]['last_contact'] = datetime.now()
        
        logger.debug(f"Tracked message sent to: {username}")
    
    def track_message_failed(self, message_data: Dict[str, Any]) -> None:
        """
        Track when a message fails to send
        
        Args:
            message_data: Failed message data
        """
        self.metrics['total_messages_failed'] += 1
        
        # Track daily stats
        date_key = datetime.now().strftime('%Y-%m-%d')
        if date_key not in self.metrics['daily_stats']:
            self.metrics['daily_stats'][date_key] = {
                'leads_processed': 0,
                'messages_sent': 0,
                'messages_failed': 0,
                'responses_received': 0,
                'conversions': 0
            }
        
        self.metrics['daily_stats'][date_key]['messages_failed'] += 1
        
        # Track hourly stats
        hour_key = datetime.now().strftime('%Y-%m-%d %H:00')
        if hour_key not in self.metrics['hourly_stats']:
            self.metrics['hourly_stats'][hour_key] = {
                'messages_sent': 0,
                'messages_failed': 0
            }
        
        self.metrics['hourly_stats'][hour_key]['messages_failed'] += 1
        
        logger.debug(f"Tracked message failed to: {message_data.get('username', 'unknown')}")
    
    def track_response_received(self, response_data: Dict[str, Any]) -> None:
        """
        Track when a response is received
        
        Args:
            response_data: Response data
        """
        self.metrics['total_responses_received'] += 1
        
        # Track daily stats
        date_key = datetime.now().strftime('%Y-%m-%d')
        if date_key not in self.metrics['daily_stats']:
            self.metrics['daily_stats'][date_key] = {
                'leads_processed': 0,
                'messages_sent': 0,
                'messages_failed': 0,
                'responses_received': 0,
                'conversions': 0
            }
        
        self.metrics['daily_stats'][date_key]['responses_received'] += 1
        
        # Track user engagement
        username = response_data.get('username')
        if username and username in self.metrics['user_engagement']:
            self.metrics['user_engagement'][username]['responses_received'] += 1
            self.metrics['user_engagement'][username]['last_contact'] = datetime.now()
        
        logger.debug(f"Tracked response received from: {username}")
    
    def track_conversion(self, conversion_data: Dict[str, Any]) -> None:
        """
        Track when a conversion occurs
        
        Args:
            conversion_data: Conversion data
        """
        self.metrics['total_conversions'] += 1
        
        # Track daily stats
        date_key = datetime.now().strftime('%Y-%m-%d')
        if date_key not in self.metrics['daily_stats']:
            self.metrics['daily_stats'][date_key] = {
                'leads_processed': 0,
                'messages_sent': 0,
                'messages_failed': 0,
                'responses_received': 0,
                'conversions': 0
            }
        
        self.metrics['daily_stats'][date_key]['conversions'] += 1
        
        # Track user engagement
        username = conversion_data.get('username')
        if username and username in self.metrics['user_engagement']:
            self.metrics['user_engagement'][username]['conversions'] += 1
        
        logger.debug(f"Tracked conversion for: {username}")
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Get summary statistics
        
        Returns:
            Dictionary with summary statistics
        """
        total_attempted = self.metrics['total_messages_sent'] + self.metrics['total_messages_failed']
        success_rate = (self.metrics['total_messages_sent'] / total_attempted * 100) if total_attempted > 0 else 0
        response_rate = (self.metrics['total_responses_received'] / self.metrics['total_messages_sent'] * 100) if self.metrics['total_messages_sent'] > 0 else 0
        conversion_rate = (self.metrics['total_conversions'] / self.metrics['total_messages_sent'] * 100) if self.metrics['total_messages_sent'] > 0 else 0
        
        return {
            'total_leads_processed': self.metrics['total_leads_processed'],
            'total_messages_sent': self.metrics['total_messages_sent'],
            'total_messages_failed': self.metrics['total_messages_failed'],
            'total_responses_received': self.metrics['total_responses_received'],
            'total_conversions': self.metrics['total_conversions'],
            'success_rate': round(success_rate, 2),
            'response_rate': round(response_rate, 2),
            'conversion_rate': round(conversion_rate, 2)
        }
    
    def get_daily_stats(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Get daily statistics for the last N days
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of daily statistics
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        daily_stats = []
        current_date = start_date
        
        while current_date <= end_date:
            date_key = current_date.strftime('%Y-%m-%d')
            stats = self.metrics['daily_stats'].get(date_key, {
                'leads_processed': 0,
                'messages_sent': 0,
                'messages_failed': 0,
                'responses_received': 0,
                'conversions': 0
            })
            
            daily_stats.append({
                'date': date_key,
                **stats
            })
            
            current_date += timedelta(days=1)
        
        return daily_stats
    
    def get_top_performing_users(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get top performing users based on engagement
        
        Args:
            limit: Number of users to return
            
        Returns:
            List of top performing users
        """
        user_stats = []
        
        for username, stats in self.metrics['user_engagement'].items():
            engagement_score = stats['responses_received'] + (stats['conversions'] * 2)
            user_stats.append({
                'username': username,
                'messages_sent': stats['messages_sent'],
                'responses_received': stats['responses_received'],
                'conversions': stats['conversions'],
                'engagement_score': engagement_score,
                'first_contact': stats['first_contact'],
                'last_contact': stats['last_contact']
            })
        
        # Sort by engagement score and return top users
        user_stats.sort(key=lambda x: x['engagement_score'], reverse=True)
        return user_stats[:limit]
    
    def export_metrics(self) -> Dict[str, Any]:
        """
        Export all metrics for saving
        
        Returns:
            Dictionary with all metrics
        """
        return {
            'metrics': self.metrics,
            'summary': self.get_summary_stats(),
            'exported_at': datetime.now().isoformat()
        }
    
    def import_metrics(self, metrics_data: Dict[str, Any]) -> None:
        """
        Import metrics from saved data
        
        Args:
            metrics_data: Metrics data to import
        """
        if 'metrics' in metrics_data:
            self.metrics = metrics_data['metrics']
            logger.info("Metrics imported successfully")
        else:
            logger.warning("No metrics data found in import") 