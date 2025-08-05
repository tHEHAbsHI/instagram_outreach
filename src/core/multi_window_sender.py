"""
Multi-Window Message Sender
Sends messages using multiple browser windows simultaneously
"""

import time
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from loguru import logger

from .multi_window_manager import MultiWindowManager
from .message_sender import MessageSender
from ..utils.message_tracker import MessageTracker


class MultiWindowSender:
    """Sends messages using multiple browser windows simultaneously"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.window_manager = MultiWindowManager()
        self.message_trackers: Dict[str, MessageTracker] = {}
        self.accounts_initialized = False
        
    def initialize_accounts(self, accounts: List[Dict], account_passwords: Dict[str, str]):
        """Initialize all account windows"""
        logger.info("Initializing multi-window setup...")
        
        for acc in accounts:
            username = acc['username']
            user_agent = acc.get('user_agent', '')
            proxy = acc.get('proxy', '')
            password = account_passwords[username]
            cookies_path = f"config/instagram_cookies_{username}.pkl"
            
            # Create window for this account
            success = self.window_manager.create_window(
                username=username,
                password=password,
                user_agent=user_agent,
                cookies_path=cookies_path,
                proxy=proxy,
                headless=self.config.get('headless_mode', False)
            )
            
            if success:
                # Initialize message tracker for this account
                tracker = MessageTracker(
                    tracking_file=self.config.get('tracking_file', 'data/unified_message_tracking.json'),
                    daily_limit=self.config.get('daily_message_limit', 100),
                    timezone_name=self.config.get('timezone', 'UTC'),
                    account_username=username
                )
                self.message_trackers[username] = tracker
                
                # Wait between account initializations
                time.sleep(10)
            else:
                logger.error(f"Failed to initialize account {username}")
        
        self.accounts_initialized = True
        logger.info(f"✅ Initialized {self.window_manager.get_window_count()} account windows")
    
    def send_messages_multi_window(self, users: List[Dict]) -> int:
        """Send messages using multiple windows simultaneously"""
        if not self.accounts_initialized:
            logger.error("Accounts not initialized. Call initialize_accounts() first.")
            return 0
        
        total_messages_sent = 0
        user_index = 0
        batch_limit = self.config.get('messages_per_batch', 50)
        daily_limit = self.config.get('daily_message_limit', 100)
        batch_pause_minutes = self.config.get('batch_pause_minutes', 60)
        
        logger.info(f"Starting multi-window messaging with {len(users)} users")
        logger.info(f"Batch limit: {batch_limit}, Daily limit: {daily_limit}")
        
        # Main messaging loop
        while user_index < len(users):
            # Get available accounts
            available_accounts = self.window_manager.get_available_accounts(batch_limit, daily_limit)
            
            if not available_accounts:
                # Check if any accounts are on break
                on_break_accounts = []
                for username in list(self.window_manager.windows.keys()):
                    stats = self.window_manager.get_account_stats(username)
                    if stats.get('is_on_break') and stats.get('break_until'):
                        on_break_accounts.append((username, stats['break_until']))
                
                if on_break_accounts:
                    # Find the soonest available account
                    soonest_account = min(on_break_accounts, key=lambda x: x[1])
                    wait_seconds = max(1, int((soonest_account[1] - datetime.now()).total_seconds()))
                    
                    logger.info(f"⏸️ All accounts on break. Waiting {wait_seconds//60} min {wait_seconds%60} sec for {soonest_account[0]}...")
                    time.sleep(min(wait_seconds, 60))  # Sleep max 1 minute at a time
                    continue
                else:
                    logger.info("🎉 All accounts have reached their daily limits!")
                    break
            
            # Select the first available account (round-robin)
            selected_username = available_accounts[0]
            stats = self.window_manager.get_account_stats(selected_username)
            
            logger.info(f"\n--- Using account: {selected_username} ---")
            logger.info(f"Account stats: {stats['messages_sent_today']}/{daily_limit} daily, "
                       f"Batch: {stats['messages_in_batch']}/{batch_limit}")
            
            # Switch to this account's window
            if not self.window_manager.switch_to_window(selected_username):
                logger.error(f"Failed to switch to window for {selected_username}")
                continue
            
            # Get the bot instance
            bot = self.window_manager.get_bot(selected_username)
            if not bot:
                logger.error(f"No bot instance found for {selected_username}")
                continue
            
            # Create message sender
            sender_config = self.config.copy()
            sender_config['username'] = selected_username
            sender = MessageSender(bot, sender_config)
            sender.message_tracker = self.message_trackers[selected_username]
            
            # Send messages in this batch
            messages_sent_in_batch = 0
            logger.info(f"📤 Starting batch for {selected_username} (target: {batch_limit} messages)")
            
            # Send messages until batch is complete or daily limit reached
            while (messages_sent_in_batch < batch_limit and 
                   user_index < len(users) and 
                   stats['messages_sent_today'] < daily_limit):
                
                if user_index >= len(users):
                    logger.info("📝 No more users to message")
                    break
                
                user = users[user_index]
                username_to_message = user['instagram_username']
                
                # Check if this user can still be messaged
                if not sender.message_tracker.can_send_message(username_to_message):
                    logger.debug(f"Skipping {username_to_message} - already messaged or limit reached")
                    user_index += 1
                    continue
                
                # Send the message
                logger.info(f"📨 Sending message to {username_to_message} using {selected_username}")
                result = bot.send_message(username_to_message, sender.food_page_message)
                
                if result is True:
                    sender.message_tracker.record_message_sent(username_to_message, sender.food_page_message, "sent")
                    messages_sent_in_batch += 1
                    total_messages_sent += 1
                    
                    # Update account state
                    self.window_manager.update_account_state(selected_username, messages_sent=1)
                    
                    logger.info(f"✅ Message sent to {username_to_message} by {selected_username}")
                    
                elif result == 'unknown':
                    logger.info(f"⚠️ Unknown user {username_to_message}, skipping...")
                    
                else:
                    sender.message_tracker.record_message_sent(username_to_message, sender.food_page_message, "failed")
                    logger.warning(f"❌ Failed to send message to {username_to_message} by {selected_username}")
                
                user_index += 1
                
                # Small delay between messages
                time.sleep(2)
                
                # Update stats for next iteration
                stats = self.window_manager.get_account_stats(selected_username)
            
            # Handle batch completion
            if messages_sent_in_batch > 0:
                logger.info(f"📊 Batch complete for {selected_username}: {messages_sent_in_batch} messages sent")
                
                # Check if daily limit reached
                if stats['messages_sent_today'] >= daily_limit:
                    logger.info(f"🎯 Daily limit reached for {selected_username}. Account done for today.")
                    # Don't close the window, just mark it as done
                    self.window_manager.update_account_state(
                        selected_username, 
                        is_on_break=True, 
                        break_until=datetime.now() + timedelta(days=1)
                    )
                    
                else:
                    # Start break period
                    break_until = datetime.now() + timedelta(minutes=batch_pause_minutes)
                    self.window_manager.update_account_state(
                        selected_username,
                        is_on_break=True,
                        break_until=break_until
                    )
                    
                    # Reset batch count
                    self.window_manager.reset_batch_count(selected_username)
                    
                    # Record break in tracker
                    self.message_trackers[selected_username].record_break_start(batch_pause_minutes)
                    
                    logger.info(f"⏸️ {selected_username} starting {batch_pause_minutes}-minute break until {break_until.strftime('%H:%M:%S')}")
            
            # Show updated statistics
            self._show_stats()
        
        return total_messages_sent
    
    def _show_stats(self):
        """Show current statistics"""
        try:
            total_messages = 0
            today_by_account = {}
            
            for username, tracker in self.message_trackers.items():
                stats = self.window_manager.get_account_stats(username)
                today_count = stats.get('messages_sent_today', 0)
                total_messages += today_count
                today_by_account[username] = today_count
            
            logger.info(f"📊 [MULTI-WINDOW] Total messages sent today: {total_messages}")
            for account, count in today_by_account.items():
                logger.info(f"📊 [MULTI-WINDOW] {account}: {count} today")
                
        except Exception as e:
            logger.warning(f"Could not load stats: {e}")
    
    def cleanup(self):
        """Clean up all windows"""
        logger.info("Cleaning up multi-window setup...")
        self.window_manager.close_all_windows()
        logger.info("✅ Multi-window cleanup completed") 