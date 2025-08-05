"""
Analytics Reporter for generating reports and insights from tracked data
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from loguru import logger


class AnalyticsReporter:
    """Generate reports and insights from analytics data"""
    
    def __init__(self, tracker):
        self.tracker = tracker
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """
        Generate a comprehensive summary report
        
        Returns:
            Dictionary with summary report data
        """
        summary_stats = self.tracker.get_summary_stats()
        daily_stats = self.tracker.get_daily_stats(7)
        top_users = self.tracker.get_top_performing_users(5)
        
        # Calculate trends
        if len(daily_stats) >= 2:
            recent_days = daily_stats[-3:]  # Last 3 days
            older_days = daily_stats[-6:-3]  # 3 days before that
            
            recent_avg_sent = sum(day['messages_sent'] for day in recent_days) / len(recent_days)
            older_avg_sent = sum(day['messages_sent'] for day in older_days) / len(older_days)
            
            if older_avg_sent > 0:
                sent_trend = ((recent_avg_sent - older_avg_sent) / older_avg_sent) * 100
            else:
                sent_trend = 0
        else:
            sent_trend = 0
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'summary_stats': summary_stats,
            'daily_stats': daily_stats,
            'top_performing_users': top_users,
            'trends': {
                'message_sent_trend': round(sent_trend, 2)
            },
            'insights': self._generate_insights(summary_stats, daily_stats, top_users)
        }
        
        return report
    
    def _generate_insights(self, summary_stats: Dict[str, Any], daily_stats: List[Dict[str, Any]], top_users: List[Dict[str, Any]]) -> List[str]:
        """
        Generate insights from the data
        
        Args:
            summary_stats: Summary statistics
            daily_stats: Daily statistics
            top_users: Top performing users
            
        Returns:
            List of insights
        """
        insights = []
        
        # Success rate insights
        if summary_stats['success_rate'] < 80:
            insights.append(f"Low success rate ({summary_stats['success_rate']}%). Consider checking Instagram settings or reducing message frequency.")
        elif summary_stats['success_rate'] > 95:
            insights.append(f"Excellent success rate ({summary_stats['success_rate']}%). Bot is performing well.")
        
        # Response rate insights
        if summary_stats['response_rate'] < 5:
            insights.append(f"Low response rate ({summary_stats['response_rate']}%). Consider improving message personalization or targeting.")
        elif summary_stats['response_rate'] > 15:
            insights.append(f"High response rate ({summary_stats['response_rate']}%). Messages are resonating well with the audience.")
        
        # Daily activity insights
        if daily_stats:
            recent_activity = sum(day['messages_sent'] for day in daily_stats[-3:])
            if recent_activity == 0:
                insights.append("No recent activity detected. Consider running the bot more frequently.")
            elif recent_activity < 10:
                insights.append(f"Low recent activity ({recent_activity} messages in 3 days). Consider increasing outreach volume.")
        
        # Top user insights
        if top_users:
            best_user = top_users[0]
            if best_user['engagement_score'] > 5:
                insights.append(f"Strong engagement with {best_user['username']} (score: {best_user['engagement_score']}). Consider similar targeting.")
        
        # Conversion insights
        if summary_stats['conversion_rate'] > 0:
            if summary_stats['conversion_rate'] < 1:
                insights.append(f"Low conversion rate ({summary_stats['conversion_rate']}%). Focus on improving follow-up sequences.")
            elif summary_stats['conversion_rate'] > 5:
                insights.append(f"Excellent conversion rate ({summary_stats['conversion_rate']}%). Current strategy is effective.")
        
        return insights
    
    def generate_daily_report(self, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate a report for a specific day
        
        Args:
            date: Date string (YYYY-MM-DD) or None for today
            
        Returns:
            Dictionary with daily report data
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Get daily stats
        daily_stats = self.tracker.get_daily_stats(1)
        day_data = next((day for day in daily_stats if day['date'] == date), None)
        
        if not day_data:
            return {
                'date': date,
                'error': 'No data available for this date'
            }
        
        # Get hourly breakdown
        hourly_data = []
        for hour_key, stats in self.tracker.metrics['hourly_stats'].items():
            if hour_key.startswith(date):
                hour = hour_key.split(' ')[1]
                hourly_data.append({
                    'hour': hour,
                    'messages_sent': stats['messages_sent'],
                    'messages_failed': stats['messages_failed']
                })
        
        # Sort hourly data
        hourly_data.sort(key=lambda x: x['hour'])
        
        report = {
            'date': date,
            'daily_stats': day_data,
            'hourly_breakdown': hourly_data,
            'summary': {
                'total_activity': day_data['messages_sent'] + day_data['messages_failed'],
                'success_rate': (day_data['messages_sent'] / (day_data['messages_sent'] + day_data['messages_failed']) * 100) if (day_data['messages_sent'] + day_data['messages_failed']) > 0 else 0,
                'peak_hour': max(hourly_data, key=lambda x: x['messages_sent'])['hour'] if hourly_data else None
            }
        }
        
        return report
    
    def generate_user_report(self, username: str) -> Dict[str, Any]:
        """
        Generate a report for a specific user
        
        Args:
            username: Instagram username
            
        Returns:
            Dictionary with user report data
        """
        user_data = self.tracker.metrics['user_engagement'].get(username)
        
        if not user_data:
            return {
                'username': username,
                'error': 'User not found in analytics data'
            }
        
        # Calculate engagement metrics
        total_contacts = user_data['messages_sent']
        response_rate = (user_data['responses_received'] / total_contacts * 100) if total_contacts > 0 else 0
        conversion_rate = (user_data['conversions'] / total_contacts * 100) if total_contacts > 0 else 0
        
        # Calculate time since last contact
        time_since_last = datetime.now() - user_data['last_contact']
        days_since_last = time_since_last.days
        
        report = {
            'username': username,
            'engagement_data': user_data,
            'metrics': {
                'total_contacts': total_contacts,
                'responses_received': user_data['responses_received'],
                'conversions': user_data['conversions'],
                'response_rate': round(response_rate, 2),
                'conversion_rate': round(conversion_rate, 2),
                'engagement_score': user_data['responses_received'] + (user_data['conversions'] * 2),
                'days_since_last_contact': days_since_last
            },
            'timeline': {
                'first_contact': user_data['first_contact'].isoformat(),
                'last_contact': user_data['last_contact'].isoformat()
            }
        }
        
        return report
    
    def export_report_to_csv(self, report_data: Dict[str, Any], filename: str) -> str:
        """
        Export report data to CSV format
        
        Args:
            report_data: Report data to export
            filename: Output filename
            
        Returns:
            Path to exported file
        """
        try:
            # Flatten the report data for CSV export
            flat_data = self._flatten_report_data(report_data)
            
            df = pd.DataFrame(flat_data)
            df.to_csv(filename, index=False)
            
            logger.info(f"Report exported to {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"Failed to export report: {str(e)}")
            raise
    
    def _flatten_report_data(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Flatten nested report data for CSV export
        
        Args:
            data: Nested report data
            
        Returns:
            List of flattened dictionaries
        """
        flattened = []
        
        if 'daily_stats' in data:
            for day in data['daily_stats']:
                flattened.append({
                    'report_type': 'daily_stats',
                    'date': day.get('date'),
                    'leads_processed': day.get('leads_processed', 0),
                    'messages_sent': day.get('messages_sent', 0),
                    'messages_failed': day.get('messages_failed', 0),
                    'responses_received': day.get('responses_received', 0),
                    'conversions': day.get('conversions', 0)
                })
        
        if 'top_performing_users' in data:
            for user in data['top_performing_users']:
                flattened.append({
                    'report_type': 'top_users',
                    'username': user.get('username'),
                    'messages_sent': user.get('messages_sent', 0),
                    'responses_received': user.get('responses_received', 0),
                    'conversions': user.get('conversions', 0),
                    'engagement_score': user.get('engagement_score', 0)
                })
        
        if 'summary_stats' in data:
            summary = data['summary_stats']
            flattened.append({
                'report_type': 'summary',
                'total_leads_processed': summary.get('total_leads_processed', 0),
                'total_messages_sent': summary.get('total_messages_sent', 0),
                'total_messages_failed': summary.get('total_messages_failed', 0),
                'total_responses_received': summary.get('total_responses_received', 0),
                'total_conversions': summary.get('total_conversions', 0),
                'success_rate': summary.get('success_rate', 0),
                'response_rate': summary.get('response_rate', 0),
                'conversion_rate': summary.get('conversion_rate', 0)
            })
        
        return flattened 