"""
Message Sender for automated Instagram outreach
"""

import time
import random
import pandas as pd
from typing import List, Dict, Any
from loguru import logger
from .instagram_bot import InstagramBot
from utils.message_tracker import MessageTracker


class MessageSender:
    """Handle automated message sending to Instagram users"""
    
    def __init__(self, instagram_bot: InstagramBot, config: Dict[str, Any]):
        self.bot = instagram_bot
        self.config = config
        self.sent_messages = []
        self.failed_messages = []
        self.unknown_message_status = []
        
        # Initialize message tracker with daily limit and timezone
        daily_limit = config.get('daily_message_limit', 100)
        timezone_name = config.get('timezone', 'UTC')
        tracking_file = config.get('tracking_file', 'data/unified_message_tracking.json')
        account_username = config.get('username', 'default')
        self.message_tracker = MessageTracker(
            tracking_file=tracking_file,
            daily_limit=daily_limit, 
            timezone_name=timezone_name,
            account_username=account_username
        )
        
        # Predefined message for food pages
        self.food_page_message = """Hey, love the work you are doing.

I'll be honest, I'm building a tool with home bakers in mind (Dont worry im not trying to sell it to you). I'd love to chat with you about it and get some feedback.

It would really help me out a lot. No worries if not"""
        
    def send_bulk_messages(self, users: List[Dict[str, Any]], message_template: str = "") -> None:
        """
        Send messages to a list of users in batches with customizable batch size and pause between batches.
        Args:
            users: List of user dictionaries with Instagram usernames
            message_template: Message template to send (optional, uses default food page message)
        """
        total_users = len(users)
        logger.info(f"Starting bulk message sending to {total_users} food pages")
        
        # Use default food page message if no template provided
        if not message_template:
            message_template = self.food_page_message
        
        # Get batch settings from config
        messages_per_batch = int(self.config.get('messages_per_batch', 50))
        batch_pause_minutes = int(self.config.get('batch_pause_minutes', 60))
        
        # Get daily stats
        daily_stats = self.message_tracker.get_daily_stats()
        logger.info(f"📊 Daily stats: {daily_stats['today_count']}/{daily_stats['daily_limit']} messages sent today")
        
        # Filter out users who have already been messaged
        filtered_users = []
        for user in users:
            username = user.get('instagram_username')
            if username and self.message_tracker.can_send_message(username):
                filtered_users.append(user)
            elif username:
                logger.info(f"Skipping {username} - already messaged or daily limit reached")
        
        logger.info(f"📋 Will send messages to {len(filtered_users)} out of {total_users} users")
        
        if not filtered_users:
            logger.warning("No users to message - all have been messaged or daily limit reached")
            return

        # New batching logic: send exactly messages_per_batch successful messages before pausing
        sent_in_current_batch = 0
        total_sent = 0
        user_index = 0
        while user_index < len(filtered_users):
            user = filtered_users[user_index]
            user_index += 1
            try:
                username = user.get('instagram_username')
                if not username:
                    logger.warning(f"Skipping user {user_index}: No Instagram username found")
                    continue

                # Double-check we can still send (in case limit was reached)
                if not self.message_tracker.can_send_message(username):
                    logger.info(f"Skipping {username} - already messaged or daily limit reached")
                    continue

                # Send message
                result = self.bot.send_message(username, message_template)

                if result is True:
                    # Record successful message
                    self.message_tracker.record_message_sent(username, message_template, "sent")

                    message_record = {
                        'username': username,
                        'message': message_template,
                        'sent_at': pd.Timestamp.now(),
                        'status': 'sent',
                        'user_data': user
                    }
                    self.sent_messages.append(message_record)
                    sent_in_current_batch += 1
                    total_sent += 1
                    logger.info(f"✅ Message {sent_in_current_batch}/{messages_per_batch} in current batch sent to {username}")
                elif result == 'unknown':
                    # Track usernames for which we could not check for existing messages
                    self.unknown_message_status.append(username)
                    logger.warning(f"Could not check for existing messages for {username}. Added to unknown_message_status list.")
                    # Optionally, treat as failed or skip
                    continue
                else:
                    # Record failed message
                    self.message_tracker.record_message_sent(username, message_template, "failed")

                    failed_record = {
                        'username': username,
                        'message': message_template,
                        'failed_at': pd.Timestamp.now(),
                        'status': 'failed',
                        'error': 'Bot send_message returned False',
                        'user_data': user
                    }
                    self.failed_messages.append(failed_record)

                    logger.error(f"❌ Failed to send message to {username}")

                # Check if we've reached the daily limit
                current_stats = self.message_tracker.get_daily_stats()
                if current_stats['today_count'] >= current_stats['daily_limit']:
                    logger.warning(f"🎯 Daily limit of {current_stats['daily_limit']} messages reached. Stopping.")
                    break

                # If batch limit reached, pause
                if sent_in_current_batch >= messages_per_batch:
                    logger.info(f"⏸️ Batch of {messages_per_batch} successful messages complete. Waiting {batch_pause_minutes} minutes before next batch...")
                    time.sleep(batch_pause_minutes * 60)
                    sent_in_current_batch = 0

                # Random delay between messages (longer delays to avoid detection)
                delay = random.uniform(
                    self.config.get('delay_min', 60),  # Minimum 60 seconds
                    self.config.get('delay_max', 180)  # Maximum 3 minutes
                )
                time.sleep(delay)

            except Exception as e:
                logger.error(f"Failed to send message to {user.get('instagram_username', 'unknown')}: {str(e)}")

                # Record failed message
                username = user.get('instagram_username')
                if username:
                    self.message_tracker.record_message_sent(username, message_template, "failed")

                # Record failure
                failed_record = {
                    'username': user.get('instagram_username'),
                    'message': message_template,
                    'failed_at': pd.Timestamp.now(),
                    'status': 'failed',
                    'error': str(e),
                    'user_data': user
                }
                self.failed_messages.append(failed_record)

                # Continue with next user
                continue

        # Final stats
        final_stats = self.message_tracker.get_daily_stats()
        logger.info(f"📊 Bulk messaging completed!")
        logger.info(f"   • Messages sent this session: {len(self.sent_messages)}")
        logger.info(f"   • Messages failed this session: {len(self.failed_messages)}")
        logger.info(f"   • Total sent today: {final_stats['today_count']}/{final_stats['daily_limit']}")
        logger.info(f"   • Remaining today: {final_stats['remaining_today']}")
    
    def load_users_from_csv(self, csv_file: str) -> List[Dict[str, Any]]:
        """
        Load users from CSV file
        
        Args:
            csv_file: Path to CSV file with user data
            
        Returns:
            List of user dictionaries
        """
        try:
            df = pd.read_csv(csv_file)
            users = df.to_dict('records')
            
            # Filter out users without Instagram usernames
            valid_users = [user for user in users if user.get('instagram_username')]
            
            logger.info(f"Loaded {len(valid_users)} valid food page users from {csv_file}")
            return valid_users
            
        except Exception as e:
            logger.error(f"Failed to load users from {csv_file}: {str(e)}")
            raise
    
    def save_results(self, output_file: str) -> None:
        """
        Save messaging results to CSV
        Also saves unknown message status usernames to a separate file.
        Args:
            output_file: Path to save results
        """
        try:
            # Combine sent and failed messages
            all_results = self.sent_messages + self.failed_messages

            if all_results:
                df = pd.DataFrame(all_results)
                df.to_csv(output_file, index=False)
                logger.info(f"Results saved to {output_file}")
            else:
                logger.warning("No results to save")

            # Save unknown message status usernames
            if self.unknown_message_status:
                unknown_file = output_file.replace('.csv', '_unknown.csv')
                pd.DataFrame({'username': self.unknown_message_status}).to_csv(unknown_file, index=False)
                logger.info(f"Usernames with unknown message status saved to {unknown_file}")

        except Exception as e:
            logger.error(f"Failed to save results: {str(e)}")
            raise

    # To retry failed or unknown usernames:
    # 1. Load the failed or unknown usernames from the saved CSV files.
    # 2. Create a new user list (dicts with 'instagram_username') for these usernames.
    # 3. Call send_bulk_messages with this new list.
    # Example:
    #   failed_df = pd.read_csv('results_failed.csv')
    #   unknown_df = pd.read_csv('results_unknown.csv')
    #   retry_users = [{'instagram_username': u} for u in pd.concat([failed_df['username'], unknown_df['username']]).unique()]
    #   sender.send_bulk_messages(retry_users, message_template)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get messaging statistics
        
        Returns:
            Dictionary with messaging statistics
        """
        total_attempted = len(self.sent_messages) + len(self.failed_messages)
        success_rate = len(self.sent_messages) / total_attempted if total_attempted > 0 else 0
        
        # Get daily stats from tracker
        daily_stats = self.message_tracker.get_daily_stats()
        
        return {
            'total_attempted': total_attempted,
            'successful': len(self.sent_messages),
            'failed': len(self.failed_messages),
            'success_rate': success_rate,
            'last_sent': max([msg['sent_at'] for msg in self.sent_messages]) if self.sent_messages else None,
            'daily_stats': daily_stats
        }
    
    def set_daily_limit(self, new_limit: int) -> None:
        """
        Update the daily message limit
        
        Args:
            new_limit: New daily limit
        """
        self.message_tracker.set_daily_limit(new_limit)
        logger.info(f"Daily message limit updated to {new_limit}")
    
    def get_daily_limit(self) -> int:
        """
        Get current daily message limit
        
        Returns:
            Current daily limit
        """
        return self.message_tracker.get_daily_limit()
    
    def export_message_history(self, output_file: str = "data/message_history.csv") -> str:
        """
        Export complete message history to CSV
        
        Args:
            output_file: Path to save CSV file
            
        Returns:
            Path to saved file
        """
        return self.message_tracker.export_to_csv(output_file) 