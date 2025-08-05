"""
Message Tracker for managing sent messages and daily limits across multiple accounts
Enhanced with break tracking and persistence
"""

import json
import pandas as pd
from datetime import datetime, date, timezone, timedelta
from typing import List, Dict, Any, Set
from loguru import logger
import glob
import threading
from pathlib import Path

try:
    import pytz
    PYTZ_AVAILABLE = True
except ImportError:
    PYTZ_AVAILABLE = False
    logger.warning("pytz not available. Install with: pip install pytz")


class MessageTracker:
    """Track sent messages and enforce daily limits across multiple accounts with break persistence"""
    
    # Class-level lock for thread safety when multiple accounts access the same file
    _file_lock = threading.Lock()
    
    def __init__(self, tracking_file: str = "data/unified_message_tracking.json", 
                 daily_limit: int = 100, timezone_name: str = "UTC", account_username: str = "default"):
        self.tracking_file = tracking_file
        self.daily_limit = daily_limit
        self.timezone_name = timezone_name
        self.account_username = account_username.lower().strip()
        
        # Initialize timezone first
        self._init_timezone()
        
        self.sent_messages = self._load_tracking_data()
        
    def _init_timezone(self):
        """Initialize and validate timezone"""
        if not PYTZ_AVAILABLE:
            logger.warning("pytz not available, using UTC")
            self.timezone_name = "UTC"
            return
            
        # Handle common timezone abbreviations and convert to proper identifiers
        timezone_mapping = {
            'EST': 'US/Eastern',
            'EDT': 'US/Eastern', 
            'PST': 'US/Pacific',
            'PDT': 'US/Pacific',
            'CST': 'US/Central',
            'CDT': 'US/Central',
            'MST': 'US/Mountain',
            'MDT': 'US/Mountain',
            'UTC': 'UTC'
        }
        
        # Convert timezone if it's a common abbreviation (case insensitive)
        original_tz = self.timezone_name
        mapped_tz = timezone_mapping.get(self.timezone_name.upper())
        if mapped_tz:
            self.timezone_name = mapped_tz
            logger.info(f"🕐 Converted timezone '{original_tz}' to '{self.timezone_name}'")
        
        # Validate timezone exists in pytz
        try:
            pytz.timezone(self.timezone_name)
            logger.info(f"🕐 Using timezone: {self.timezone_name}")
        except pytz.exceptions.UnknownTimeZoneError:
            logger.warning(f"⚠️ Unknown timezone '{self.timezone_name}', falling back to UTC")
            self.timezone_name = 'UTC'
        
    def _get_timezone(self):
        """Get timezone object"""
        if not PYTZ_AVAILABLE:
            return timezone.utc
        
        try:
            return pytz.timezone(self.timezone_name)
        except Exception as e:
            logger.error(f"Error getting timezone {self.timezone_name}: {str(e)}")
            return timezone.utc
    
    def _get_current_date(self) -> str:
        """Get current date in the specified timezone"""
        try:
            if PYTZ_AVAILABLE:
                tz = self._get_timezone()
                current_time = datetime.now(tz)
                logger.debug(f"Current time in {self.timezone_name}: {current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
            else:
                # Fallback to UTC if pytz not available
                current_time = datetime.now(timezone.utc)
                logger.warning(f"pytz not available, using UTC instead of {self.timezone_name}")
            
            return current_time.date().isoformat()
        except Exception as e:
            logger.error(f"Error getting current date: {str(e)}")
            # Fallback to local time
            return date.today().isoformat()
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp in the specified timezone"""
        try:
            if PYTZ_AVAILABLE:
                tz = self._get_timezone()
                return datetime.now(tz).isoformat()
            else:
                return datetime.now(timezone.utc).isoformat()
        except Exception as e:
            logger.error(f"Error getting current timestamp: {str(e)}")
            return datetime.now().isoformat()
    
    def _get_timezone_aware_now(self) -> datetime:
        """Get current datetime in the configured timezone"""
        try:
            if PYTZ_AVAILABLE:
                tz = self._get_timezone()
                return datetime.now(tz)
            else:
                return datetime.now(timezone.utc)
        except Exception as e:
            logger.error(f"Error getting timezone-aware now: {str(e)}")
            return datetime.now()
        
    def _load_tracking_data(self) -> Dict[str, Any]:
        """Load existing tracking data from file with thread safety"""
        with self._file_lock:
            try:
                tracking_path = Path(self.tracking_file)
                if tracking_path.exists():
                    with open(self.tracking_file, 'r') as f:
                        data = json.load(f)
                        logger.info(f"Loaded existing unified tracking data with {len(data.get('sent_messages', []))} tracked messages")
                        
                        # Ensure break_status exists in the data structure
                        if 'break_status' not in data:
                            data['break_status'] = {}
                        
                        return data
                else:
                    # Create directory if it doesn't exist using pathlib
                    tracking_path.parent.mkdir(parents=True, exist_ok=True)
                    return {
                        'sent_messages': [],
                        'daily_counts': {
                            'overall': {},  # Overall daily counts across all accounts
                            'by_account': {}  # Per-account daily counts
                        },
                        'break_status': {},  # Track break status per account
                        'last_reset': self._get_current_date(),
                        'timezone': self.timezone_name
                    }
            except Exception as e:
                logger.error(f"Failed to load tracking data: {str(e)}")
                # Ensure directory exists for the tracking file using pathlib
                tracking_path = Path(self.tracking_file)
                tracking_path.parent.mkdir(parents=True, exist_ok=True)
                return {
                    'sent_messages': [],
                    'daily_counts': {
                        'overall': {},
                        'by_account': {}
                    },
                    'break_status': {},
                    'last_reset': self._get_current_date(),
                    'timezone': self.timezone_name
                }
    
    def _save_tracking_data(self) -> None:
        """Save tracking data to file with thread safety"""
        with self._file_lock:
            try:
                # Ensure directory exists before saving
                tracking_path = Path(self.tracking_file)
                tracking_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(self.tracking_file, 'w') as f:
                    json.dump(self.sent_messages, f, indent=2, default=str)
                logger.debug("Unified tracking data saved successfully")
            except Exception as e:
                logger.error(f"Failed to save tracking data: {str(e)}")
    
    def _reset_daily_count_if_needed(self) -> None:
        """Reset daily count if it's a new day"""
        today = self._get_current_date()
        last_reset = self.sent_messages.get('last_reset', today)
        
        if last_reset != today:
            logger.info(f"New day detected in {self.timezone_name} timezone. Resetting daily count from {last_reset} to {today}")
            self.sent_messages['daily_counts'] = {
                'overall': {},
                'by_account': {}
            }
            # Reset break status for new day
            self.sent_messages['break_status'] = {}
            self.sent_messages['last_reset'] = today
            self.sent_messages['timezone'] = self.timezone_name
            self._save_tracking_data()

    def record_break_start(self, break_duration_minutes: int) -> None:
        """
        Record when an account starts a break
        
        Args:
            break_duration_minutes: Duration of the break in minutes
        """
        # Use timezone-aware datetime for break calculations
        now = self._get_timezone_aware_now()
        break_end_time = now + timedelta(minutes=break_duration_minutes)
        
        # Initialize break_status if it doesn't exist
        if 'break_status' not in self.sent_messages:
            self.sent_messages['break_status'] = {}
        
        self.sent_messages['break_status'][self.account_username] = {
            'break_start': now.isoformat(),
            'break_end': break_end_time.isoformat(),
            'break_duration_minutes': break_duration_minutes,
            'timezone': self.timezone_name
        }
        
        self._save_tracking_data()
        logger.info(f"🕐 Break recorded for {self.account_username}: {break_duration_minutes} minutes until {break_end_time.strftime('%H:%M:%S %Z')}")

    def get_next_available_time(self) -> datetime:
        """
        Get the next time this account will be available (after break ends)
        
        Returns:
            datetime when account will be available
        """
        # Check if account is currently on break
        break_status = self.sent_messages.get('break_status', {})
        account_break = break_status.get(self.account_username)
        print(account_break, "account_break")
        
        if account_break:
            try:
                break_end_str = account_break.get('break_end')
                if break_end_str:
                    # Parse the break end time
                    break_end = datetime.fromisoformat(break_end_str.replace('Z', '+00:00'))
                    
                    # Get current time in the same timezone context
                    now = self._get_timezone_aware_now()
                    
                    # Convert both to naive datetime for comparison if needed
                    if break_end.tzinfo is not None and now.tzinfo is not None:
                        # Both are timezone-aware, compare directly
                        if break_end > now:
                            logger.debug(f"Account {self.account_username} on break until {break_end}")
                            # Return naive datetime for compatibility
                            return break_end.replace(tzinfo=None)
                    elif break_end.tzinfo is None and now.tzinfo is None:
                        # Both are naive, compare directly
                        if break_end > now:
                            logger.debug(f"Account {self.account_username} on break until {break_end}")
                            return break_end
                    else:
                        # Mixed timezone awareness, convert to naive for comparison
                        break_end_naive = break_end.replace(tzinfo=None) if break_end.tzinfo else break_end
                        now_naive = now.replace(tzinfo=None) if now.tzinfo else now
                        if break_end_naive > now_naive:
                            logger.debug(f"Account {self.account_username} on break until {break_end_naive}")
                            return break_end_naive
                    
                    # Break has ended, remove it from status
                    logger.debug(f"Break ended for {self.account_username}, removing from break status")
                    del self.sent_messages['break_status'][self.account_username]
                    self._save_tracking_data()
                    
            except Exception as e:
                logger.error(f"Error parsing break time for {self.account_username}: {e}")
                # Clear invalid break status
                if self.account_username in self.sent_messages.get('break_status', {}):
                    del self.sent_messages['break_status'][self.account_username]
                    self._save_tracking_data()
        
        # Account is available now - return current time as naive datetime
        current_time = self._get_timezone_aware_now()
        return current_time.replace(tzinfo=None) if current_time.tzinfo else current_time

    def is_on_break(self) -> bool:
        """
        Check if this account is currently on break
        
        Returns:
            True if account is on break, False otherwise
        """
        next_available = self.get_next_available_time()
        current_time = self._get_timezone_aware_now()
        current_time_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
        return next_available > current_time_naive

    def get_break_remaining_minutes(self) -> int:
        """
        Get remaining break time in minutes
        
        Returns:
            Minutes remaining in break, 0 if not on break
        """
        next_available = self.get_next_available_time()
        current_time = self._get_timezone_aware_now()
        current_time_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
        
        if next_available > current_time_naive:
            remaining = next_available - current_time_naive
            return int(remaining.total_seconds() / 60)
        return 0
    
    def has_message_been_sent(self, username: str) -> bool:
        """
        Check if a message has already been sent to a username by ANY account
        
        Args:
            username: Instagram username to check
            
        Returns:
            True if message was already sent by any account, False otherwise
        """
        username_lower = username.lower().strip()
        
        for message in self.sent_messages.get('sent_messages', []):
            if message.get('username', '').lower().strip() == username_lower:
                sent_by = message.get('sent_by_account', 'unknown')
                sent_date = message.get('sent_date', 'unknown')
                logger.debug(f"Message already sent to {username} by {sent_by} on {sent_date}")
                return True
        
        return False

    def get_today_message_count(self, account_username: str = "") -> int:
        """
        Get the number of messages sent today

        Args:
            account_username: If provided, get count for specific account. Otherwise get overall count.
            
        Returns:
            Number of messages sent today
        """
        self._reset_daily_count_if_needed()
        today = self._get_current_date()
        
        if account_username:
            # Get count for specific account
            account_username = account_username.lower().strip()
            return self.sent_messages.get('daily_counts', {}).get('by_account', {}).get(account_username, {}).get(today, 0)
        else:
            # Get overall count
            return self.sent_messages.get('daily_counts', {}).get('overall', {}).get(today, 0)
    
    def can_send_message(self, username: str) -> bool:
        """
        Check if a message can be sent to a username
        
        Args:
            username: Instagram username to check
            
        Returns:
            True if message can be sent, False otherwise
        """
        # Check if account is on break
        if self.is_on_break():
            remaining_minutes = self.get_break_remaining_minutes()
            logger.info(f"Account {self.account_username} is on break for {remaining_minutes} more minutes")
            return False
        
        # Check if already sent by ANY account
        if self.has_message_been_sent(username):
            logger.info(f"Message already sent to {username} by another account - skipping")
            return False
        
        # Check account-specific daily limit
        account_today_count = self.get_today_message_count(self.account_username)
        if account_today_count >= self.daily_limit:
            logger.warning(f"Daily limit of {self.daily_limit} messages reached for account {self.account_username}. Cannot send to {username}")
            return False
        
        return True
    
    def record_message_sent(self, username: str, message: str = "", status: str = "sent") -> None:
        """
        Record that a message was sent to a username
        
        Args:
            username: Instagram username
            message: Message content (optional)
            status: Message status (sent, failed, etc.)
        """
        today = self._get_current_date()
        timestamp = self._get_current_timestamp()
        
        # Record the message
        message_record = {
            'username': username.lower().strip(),
            'message': message,
            'status': status,
            'sent_date': today,
            'sent_timestamp': timestamp,
            'sent_by_account': self.account_username,
            'timezone': self.timezone_name
        }
        
        self.sent_messages.setdefault('sent_messages', []).append(message_record)
        
        # Update daily counts
        if status == "sent":
            # Initialize structure if needed
            if 'daily_counts' not in self.sent_messages:
                self.sent_messages['daily_counts'] = {'overall': {}, 'by_account': {}}
            
            daily_counts = self.sent_messages['daily_counts']
            
            # Update overall count
            daily_counts['overall'][today] = daily_counts['overall'].get(today, 0) + 1
            
            # Update account-specific count
            if self.account_username not in daily_counts['by_account']:
                daily_counts['by_account'][self.account_username] = {}
            daily_counts['by_account'][self.account_username][today] = \
                daily_counts['by_account'][self.account_username].get(today, 0) + 1
        
        # Save tracking data
        self._save_tracking_data()
        
        overall_count = self.get_today_message_count()
        account_count = self.get_today_message_count(self.account_username)
        logger.info(f"Recorded message to {username} by {self.account_username}. "
                   f"Account: {account_count}/{self.daily_limit}, Overall: {overall_count}")
    
    def get_sent_usernames(self) -> Set[str]:
        """
        Get set of usernames that have already been messaged by ANY account
        
        Returns:
            Set of usernames that have been messaged
        """
        return {msg.get('username', '').lower().strip() 
                for msg in self.sent_messages.get('sent_messages', [])}
    
    def get_daily_stats(self) -> Dict[str, Any]:
        """
        Get daily messaging statistics
        
        Returns:
            Dictionary with daily stats including overall and account-specific data
        """
        self._reset_daily_count_if_needed()
        today = self._get_current_date()
        
        overall_count = self.get_today_message_count()
        account_count = self.get_today_message_count(self.account_username)
        
        # Get break info
        break_remaining = self.get_break_remaining_minutes()
        is_on_break = self.is_on_break()
        
        return {
            'overall': {
                'today_count': overall_count,
                'total_sent': len(self.sent_messages.get('sent_messages', [])),
            },
            'account': {
                'username': self.account_username,
                'today_count': account_count,
                'daily_limit': self.daily_limit,
                'remaining_today': max(0, self.daily_limit - account_count),
                'is_on_break': is_on_break,
                'break_remaining_minutes': break_remaining,
            },
            'today_date': today,
            'timezone': self.timezone_name
        }
    
    def get_account_stats(self, account_username: str) -> Dict[str, Any]:
        """
        Get stats for a specific account
        
        Args:
            account_username: Username to get stats for
            
        Returns:
            Dictionary with account stats
        """
        account_username = account_username.lower().strip()
        today = self._get_current_date()
        account_count = self.get_today_message_count(account_username)
        
        # Count total messages sent by this account
        total_by_account = sum(1 for msg in self.sent_messages.get('sent_messages', [])
                              if msg.get('sent_by_account', '').lower().strip() == account_username)
        
        # Check break status for this account
        break_status = self.sent_messages.get('break_status', {}).get(account_username, {})
        is_on_break = False
        break_remaining = 0
        
        if break_status:
            try:
                break_end_str = break_status.get('break_end')
                if break_end_str:
                    break_end = datetime.fromisoformat(break_end_str.replace('Z', '+00:00'))
                    current_time = self._get_timezone_aware_now()
                    
                    # Handle timezone awareness
                    if break_end.tzinfo is not None and current_time.tzinfo is not None:
                        if break_end > current_time:
                            is_on_break = True
                            break_remaining = int((break_end - current_time).total_seconds() / 60)
                    else:
                        # Convert to naive for comparison
                        break_end_naive = break_end.replace(tzinfo=None) if break_end.tzinfo else break_end
                        current_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
                        if break_end_naive > current_naive:
                            is_on_break = True
                            break_remaining = int((break_end_naive - current_naive).total_seconds() / 60)
            except Exception as e:
                logger.error(f"Error checking break status for {account_username}: {e}")
        
        return {
            'username': account_username,
            'today_count': account_count,
            'daily_limit': self.daily_limit,
            'remaining_today': max(0, self.daily_limit - account_count),
            'total_sent': total_by_account,
            'today_date': today,
            'is_on_break': is_on_break,
            'break_remaining_minutes': break_remaining
        }
    
    def export_to_csv(self, output_file: str = "data/unified_message_history.csv") -> str:
        """
        Export message history to CSV
        
        Args:
            output_file: Path to save CSV file
            
        Returns:
            Path to saved file
        """
        try:
            messages = self.sent_messages.get('sent_messages', [])
            if messages:
                # Ensure output directory exists
                output_path = Path(output_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                df = pd.DataFrame(messages)
                df.to_csv(output_file, index=False)
                logger.info(f"Exported {len(messages)} message records to {output_file}")
                return output_file
            else:
                logger.warning("No message history to export")
                return ""
        except Exception as e:
            logger.error(f"Failed to export message history: {str(e)}")
            return ""
    
    def set_daily_limit(self, new_limit: int) -> None:
        """
        Update the daily message limit
        
        Args:
            new_limit: New daily limit
        """
        self.daily_limit = new_limit
        logger.info(f"Daily message limit updated to {new_limit} for account {self.account_username}")
    
    def get_daily_limit(self) -> int:
        """
        Get current daily message limit
        
        Returns:
            Current daily limit
        """
        return self.daily_limit
    
    def set_timezone(self, timezone_name: str) -> None:
        """
        Update the timezone for daily resets
        
        Args:
            timezone_name: New timezone (e.g., 'UTC', 'EST', 'PST')
        """
        self.timezone_name = timezone_name
        self._init_timezone()  # Re-initialize timezone with new value
        logger.info(f"Timezone updated to {self.timezone_name}")
    
    def get_timezone(self) -> str:
        """
        Get current timezone
        
        Returns:
            Current timezone
        """
        return self.timezone_name 

    def get_all_account_break_status(self) -> Dict[str, Dict[str, Any]]:
        """
        Get break status for all accounts
        
        Returns:
            Dictionary with break status for each account
        """
        break_status = {}
        accounts_on_break = self.sent_messages.get('break_status', {})
        current_time = self._get_timezone_aware_now()
        
        for account, break_info in accounts_on_break.items():
            try:
                break_end_str = break_info.get('break_end')
                if break_end_str:
                    break_end = datetime.fromisoformat(break_end_str.replace('Z', '+00:00'))
                    
                    # Handle timezone awareness consistently
                    if break_end.tzinfo is not None and current_time.tzinfo is not None:
                        if break_end > current_time:
                            remaining_minutes = int((break_end - current_time).total_seconds() / 60)
                            break_status[account] = {
                                'is_on_break': True,
                                'break_end': break_end,
                                'remaining_minutes': remaining_minutes,
                                'break_duration': break_info.get('break_duration_minutes', 0)
                            }
                        else:
                            break_status[account] = {'is_on_break': False}
                    else:
                        # Convert to naive for comparison
                        break_end_naive = break_end.replace(tzinfo=None) if break_end.tzinfo else break_end
                        current_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
                        if break_end_naive > current_naive:
                            remaining_minutes = int((break_end_naive - current_naive).total_seconds() / 60)
                            break_status[account] = {
                                'is_on_break': True,
                                'break_end': break_end_naive,
                                'remaining_minutes': remaining_minutes,
                                'break_duration': break_info.get('break_duration_minutes', 0)
                            }
                        else:
                            break_status[account] = {'is_on_break': False}
                else:
                    break_status[account] = {'is_on_break': False}
            except Exception as e:
                logger.error(f"Error checking break status for {account}: {e}")
                break_status[account] = {'is_on_break': False}
        
        return break_status

    @staticmethod
    def get_total_messages_all_accounts(tracking_file: str = "data/unified_message_tracking.json") -> Dict[str, Any]:
        """Get aggregated statistics across all accounts from unified tracking file."""
        try:
            tracking_path = Path(tracking_file)
            if not tracking_path.exists():
                return {
                    'total_messages': 0,
                    'account_breakdown': {},
                    'today_overall': 0,
                    'today_by_account': {},
                    'break_status': {}
                }
                
            with open(tracking_file, 'r') as f:
                data = json.load(f)
                
            total_messages = len(data.get('sent_messages', []))
            
            # Get stats by account
            account_stats = {}
            for msg in data.get('sent_messages', []):
                account = msg.get('sent_by_account', 'unknown')
                if account not in account_stats:
                    account_stats[account] = 0
                account_stats[account] += 1
            
            # Get today's counts using current date (this should use the saved timezone from the data)
            today = datetime.now().date().isoformat()  # This might need timezone adjustment
            daily_counts = data.get('daily_counts', {})
            overall_today = daily_counts.get('overall', {}).get(today, 0)
            accounts_today = daily_counts.get('by_account', {})
            
            # Get break status for all accounts
            break_status = {}
            accounts_on_break = data.get('break_status', {})
            
            for account, break_info in accounts_on_break.items():
                try:
                    break_end_str = break_info.get('break_end')
                    if break_end_str:
                        break_end = datetime.fromisoformat(break_end_str.replace('Z', '+00:00'))
                        current_time = datetime.now()
                        
                        # Convert to naive for comparison to avoid timezone issues
                        break_end_naive = break_end.replace(tzinfo=None) if break_end.tzinfo else break_end
                        
                        if break_end_naive > current_time:
                            remaining_minutes = int((break_end_naive - current_time).total_seconds() / 60)
                            break_status[account] = {
                                'is_on_break': True,
                                'remaining_minutes': remaining_minutes
                            }
                        else:
                            break_status[account] = {'is_on_break': False}
                    else:
                        break_status[account] = {'is_on_break': False}
                except Exception as e:
                    logger.error(f"Error checking break status for {account}: {e}")
                    break_status[account] = {'is_on_break': False}
            
            return {
                'total_messages': total_messages,
                'account_breakdown': account_stats,
                'today_overall': overall_today,
                'today_by_account': {acc: counts.get(today, 0) for acc, counts in accounts_today.items()},
                'break_status': break_status
            }
        except Exception as e:
            logger.error(f"Error getting total messages: {e}")
            return {
                'total_messages': 0,
                'account_breakdown': {},
                'today_overall': 0,
                'today_by_account': {},
                'break_status': {}
            }