"""
Multi-Window Manager for Instagram Bot
Manages multiple browser windows for different accounts simultaneously
"""

import time
import threading
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from loguru import logger
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from .instagram_bot import InstagramBot


class MultiWindowManager:
    """Manages multiple browser windows for different Instagram accounts"""
    
    def __init__(self):
        self.windows: Dict[str, Dict] = {}  # username -> window_info
        self.lock = threading.Lock()
        
    def create_window(self, username: str, password: str, user_agent: str = '', 
                     cookies_path: str = '', proxy: str = '', headless: bool = False) -> bool:
        """Create a new browser window for an account"""
        try:
            with self.lock:
                if username in self.windows:
                    logger.warning(f"Window for {username} already exists")
                    return True
                
                logger.info(f"Creating new browser window for {username}")
                
                # Create bot instance
                bot = InstagramBot(
                    username=username,
                    password=password,
                    headless=headless,
                    user_agent=user_agent,
                    cookies_path=cookies_path,
                    proxy=proxy
                )
                
                # Setup driver
                bot.setup_driver()
                
                # Login
                if not bot.login():
                    logger.error(f"Failed to login {username}")
                    bot.close()
                    return False
                
                # Store window info
                self.windows[username] = {
                    'bot': bot,
                    'driver': bot.driver,
                    'window_handle': bot.driver.current_window_handle,
                    'created_at': datetime.now(),
                    'last_used': datetime.now(),
                    'messages_sent_today': 0,
                    'messages_in_batch': 0,
                    'is_on_break': False,
                    'break_until': None
                }
                
                logger.info(f"✅ Successfully created window for {username}")
                return True
                
        except Exception as e:
            logger.error(f"Error creating window for {username}: {str(e)}")
            return False
    
    def switch_to_window(self, username: str) -> bool:
        """Switch to the window for a specific account"""
        try:
            with self.lock:
                if username not in self.windows:
                    logger.error(f"No window found for {username}")
                    return False
                
                window_info = self.windows[username]
                driver = window_info['driver']
                
                # Switch to the window
                driver.switch_to.window(window_info['window_handle'])
                window_info['last_used'] = datetime.now()
                
                logger.debug(f"Switched to window for {username}")
                return True
                
        except Exception as e:
            logger.error(f"Error switching to window for {username}: {str(e)}")
            return False
    
    def get_bot(self, username: str) -> Optional[InstagramBot]:
        """Get the bot instance for an account"""
        with self.lock:
            if username in self.windows:
                return self.windows[username]['bot']
            return None
    
    def update_account_state(self, username: str, messages_sent: int = 0, 
                           is_on_break: bool = False, break_until: datetime = None):
        """Update the state of an account"""
        with self.lock:
            if username in self.windows:
                window_info = self.windows[username]
                window_info['messages_sent_today'] += messages_sent
                window_info['messages_in_batch'] += messages_sent
                window_info['is_on_break'] = is_on_break
                window_info['break_until'] = break_until
                window_info['last_used'] = datetime.now()
    
    def reset_batch_count(self, username: str):
        """Reset the batch message count for an account"""
        with self.lock:
            if username in self.windows:
                self.windows[username]['messages_in_batch'] = 0
    
    def is_account_available(self, username: str, batch_limit: int, daily_limit: int) -> bool:
        """Check if an account is available for messaging"""
        with self.lock:
            if username not in self.windows:
                return False
            
            window_info = self.windows[username]
            
            # Check if daily limit reached
            if window_info['messages_sent_today'] >= daily_limit:
                return False
            
            # Check if batch limit reached
            if window_info['messages_in_batch'] >= batch_limit:
                return False
            
            # Check if on break
            if window_info['is_on_break'] and window_info['break_until']:
                if datetime.now() < window_info['break_until']:
                    return False
                else:
                    # Break is over
                    window_info['is_on_break'] = False
                    window_info['break_until'] = None
            
            return True
    
    def get_available_accounts(self, batch_limit: int, daily_limit: int) -> List[str]:
        """Get list of available accounts"""
        available = []
        with self.lock:
            for username in self.windows:
                if self.is_account_available(username, batch_limit, daily_limit):
                    available.append(username)
        return available
    
    def get_account_stats(self, username: str) -> Dict:
        """Get statistics for an account"""
        with self.lock:
            if username in self.windows:
                window_info = self.windows[username]
                return {
                    'messages_sent_today': window_info['messages_sent_today'],
                    'messages_in_batch': window_info['messages_in_batch'],
                    'is_on_break': window_info['is_on_break'],
                    'break_until': window_info['break_until'],
                    'last_used': window_info['last_used']
                }
            return {}
    
    def close_window(self, username: str):
        """Close a specific window"""
        try:
            with self.lock:
                if username in self.windows:
                    window_info = self.windows[username]
                    if window_info['bot']:
                        window_info['bot'].close()
                    del self.windows[username]
                    logger.info(f"Closed window for {username}")
        except Exception as e:
            logger.error(f"Error closing window for {username}: {str(e)}")
    
    def close_all_windows(self):
        """Close all windows"""
        try:
            with self.lock:
                for username in list(self.windows.keys()):
                    self.close_window(username)
                logger.info("All windows closed")
        except Exception as e:
            logger.error(f"Error closing all windows: {str(e)}")
    
    def get_window_count(self) -> int:
        """Get the number of active windows"""
        with self.lock:
            return len(self.windows)
    
    def is_window_exists(self, username: str) -> bool:
        """Check if a window exists for an account"""
        with self.lock:
            return username in self.windows 