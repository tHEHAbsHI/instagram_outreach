#!/usr/bin/env python3
"""
Instagram Bot - Main Application
Automated Instagram outreach for food pages with unified message tracking
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
from loguru import logger

# Add timezone support
try:
    import pytz
    PYTZ_AVAILABLE = True
except ImportError:
    PYTZ_AVAILABLE = False
    logger.warning("pytz not available. Install with: pip install pytz")

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.core.lead_processor import LeadProcessor
from src.core.instagram_bot import InstagramBot
from src.core.message_sender import MessageSender
from src.core.multi_window_sender import MultiWindowSender
from src.utils.config import config
from src.utils.csv_handler import CSVHandler
from src.analytics.tracker import AnalyticsTracker


def get_timezone_aware_now(timezone_name: str = "UTC") -> datetime:
    """Get current datetime in the specified timezone"""
    if not PYTZ_AVAILABLE:
        logger.warning("pytz not available, using UTC")
        return datetime.now()
    
    # Handle common timezone abbreviations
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
    
    mapped_tz = timezone_mapping.get(timezone_name.upper(), timezone_name)
    
    try:
        tz = pytz.timezone(mapped_tz)
        return datetime.now(tz)
    except pytz.exceptions.UnknownTimeZoneError:
        logger.warning(f"Unknown timezone '{timezone_name}', using UTC")
        return datetime.now(pytz.UTC)
    except Exception as e:
        logger.error(f"Error getting timezone-aware time: {e}")
        return datetime.now()


def setup_logging():
    """Setup logging configuration"""
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    logger.add(
        "logs/instagram_bot.log",
        rotation="10 MB",
        retention="7 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG"
    )


def process_leads_mode():
    """Process raw leads to extract restaurant usernames"""
    logger.info("Starting lead processing mode...")
    
    # Initialize lead processor with config
    processor = LeadProcessor(config.get('gemini_api_key'), config.config)
    
    # Get input and output files
    input_file = config.get('raw_leads_file', 'data/raw_leads.csv')
    output_file = config.get('processed_leads_file', 'data/processed_leads.csv')
    
    # Get chunk size from config
    chunk_size = config.get('chunk_size', 100)
    logger.info(f"Using chunk size: {chunk_size} rows")
    
    # Ensure input file exists
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        logger.info("Please place your CSV file with Instagram data in the data/ folder")
        return
    
    # Process leads
    try:
        result_file = processor.batch_process(input_file, output_file, chunk_size)
        logger.info(f"✅ Lead processing completed! Results saved to: {result_file}")
        
        # Show summary only if the result file exists
        if os.path.exists(result_file):
            csv_handler = CSVHandler()
            processed_data = csv_handler.load_processed_leads(os.path.basename(result_file))
            logger.info(f"📊 Extracted {len(processed_data)} restaurant usernames")
        else:
            logger.warning("No processed leads file was created")
        
    except Exception as e:
        logger.error(f"❌ Lead processing failed: {str(e)}")


def get_public_ip():
    import requests
    try:
        return requests.get('https://api.ipify.org').text.strip()
    except Exception:
        return None


def send_messages_mode_multi_window():
    """Send messages using multiple browser windows simultaneously - BANDWIDTH OPTIMIZED"""
    import time
    from datetime import datetime, timedelta
    logger.info("Starting multi-window messaging mode - BANDWIDTH OPTIMIZED")
    logger.info("🚀 This mode keeps browser windows open and switches between them")

    processed_file = config.get('processed_leads_file', 'data/processed_leads.csv')
    if not os.path.exists(processed_file):
        logger.error(f"Processed leads file not found: {processed_file}")
        logger.info("Please run lead processing first: python main.py --mode process")
        return
    
    accounts = config.get('accounts', [])
    if not accounts:
        logger.error("No accounts found in config.yaml under 'accounts'.")
        return
        
    from getpass import getpass
    account_passwords = {}
    for acc in accounts:
        username = acc['username']
        pw = os.getenv(f'INSTAGRAM_PASSWORD_{username.upper()}') or os.getenv('INSTAGRAM_PASSWORD')
        if not pw:
            pw = getpass(f"Enter password for {username}: ")
        account_passwords[username] = pw

    # Use unified tracking file
    unified_tracking_file = "data/unified_message_tracking.json"
    
    # Get timezone from config
    timezone_name = config.get('timezone', 'UTC')
    logger.info(f"🕐 Using timezone: {timezone_name}")
    
    # Load users
    users = None
    try:
        dummy_bot = InstagramBot(username='dummy', password='dummy', user_agent='', cookies_path='config/instagram_cookies_dummy.pkl')
        dummy_sender = MessageSender(dummy_bot, config.config.copy())
        users = dummy_sender.load_users_from_csv(processed_file)
    except Exception as e:
        logger.error(f"Failed to load users: {str(e)}")
        return
    
    if not users:
        logger.warning("No valid users found in processed leads")
        return
    
    # Load unified message tracker to check which users have already been messaged
    from src.utils.message_tracker import MessageTracker
    unified_tracker = MessageTracker(
        tracking_file=unified_tracking_file,
        daily_limit=config.get('daily_message_limit', 100),
        timezone_name=timezone_name,
        account_username="system"  # Dummy account for loading data
    )
    
    already_messaged = unified_tracker.get_sent_usernames()
    logger.info(f"📊 Users already messaged by all accounts: {len(already_messaged)}")
    
    # Filter out users who have already been messaged
    available_users = [user for user in users 
                      if user['instagram_username'].lower().strip() not in already_messaged]
    logger.info(f"📊 Available users to message: {len(available_users)}")
    
    if not available_users:
        logger.info("✅ All users have already been messaged!")
        return
    
    # Prepare configuration for multi-window sender
    sender_config = config.config.copy()
    sender_config.update({
        'daily_message_limit': config.get('daily_message_limit', 100),
        'messages_per_batch': config.get('messages_per_batch', 50),
        'batch_pause_minutes': config.get('batch_pause_minutes', 60),
        'timezone': timezone_name,
        'tracking_file': unified_tracking_file,
        'headless_mode': config.get('headless_mode', False)
    })
    
    # Initialize multi-window sender
    multi_sender = MultiWindowSender(sender_config)
    
    try:
        # Initialize all account windows
        logger.info("🔧 Initializing all account windows...")
        multi_sender.initialize_accounts(accounts, account_passwords)
        
        if not multi_sender.accounts_initialized:
            logger.error("Failed to initialize accounts")
            return
        
        # Send messages using multi-window approach
        logger.info("📤 Starting multi-window messaging...")
        total_messages_sent = multi_sender.send_messages_multi_window(available_users)
        
        # Final summary
        logger.info(f"\n🎉 Multi-window messaging completed!")
        logger.info(f"📊 Total messages sent: {total_messages_sent}")
        
        # Show final statistics
        try:
            final_stats = MessageTracker.get_total_messages_all_accounts(unified_tracking_file)
            logger.info(f"📊 Final Statistics:")
            logger.info(f"   • Total messages (all time): {final_stats['total_messages']}")
            logger.info(f"   • Messages sent today: {final_stats['today_overall']}")
            
            for account, count in final_stats['today_by_account'].items():
                total_by_account = final_stats['account_breakdown'].get(account, 0)
                logger.info(f"   • {account}: {count} today, {total_by_account} total")
        except Exception as e:
            logger.error(f"Could not generate final stats: {e}")
            
    except KeyboardInterrupt:
        logger.info("🛑 Multi-window messaging interrupted by user")
    except Exception as e:
        logger.error(f"❌ Error during multi-window messaging: {str(e)}")
    finally:
        # Clean up all windows
        logger.info("🧹 Cleaning up browser windows...")
        multi_sender.cleanup()
        logger.info("✅ Cleanup completed")


def send_messages_mode_multi_account():
    """Send messages using multiple Instagram accounts with unified tracking system and proper break management."""
    import time
    from datetime import datetime, timedelta
    logger.info("Starting enhanced multi-account message sending mode with break persistence...")

    processed_file = config.get('processed_leads_file', 'data/processed_leads.csv')
    if not os.path.exists(processed_file):
        logger.error(f"Processed leads file not found: {processed_file}")
        logger.info("Please run lead processing first: python main.py --mode process")
        return
    
    accounts = config.get('accounts', [])
    if not accounts:
        logger.error("No accounts found in config.yaml under 'accounts'.")
        return
        
    from getpass import getpass
    account_passwords = {}
    for acc in accounts:
        username = acc['username']
        pw = os.getenv(f'INSTAGRAM_PASSWORD_{username.upper()}') or os.getenv('INSTAGRAM_PASSWORD')
        if not pw:
            pw = getpass(f"Enter password for {username}: ")
        account_passwords[username] = pw

    # Use unified tracking file
    unified_tracking_file = "data/unified_message_tracking.json"
    
    # Get timezone from config
    timezone_name = config.get('timezone', 'UTC')
    logger.info(f"🕐 Using timezone: {timezone_name}")
    
    sender_config = config.config.copy()
    sender_config['daily_message_limit'] = config.get('daily_message_limit', 100)
    sender_config['timezone'] = timezone_name
    sender_config['messages_per_batch'] = config.get('messages_per_batch', 50)
    sender_config['batch_pause_minutes'] = config.get('batch_pause_minutes', 60)
    
    users = None
    try:
        dummy_bot = InstagramBot(username='dummy', password='dummy', user_agent='', cookies_path='config/instagram_cookies_dummy.pkl')
        dummy_sender = MessageSender(dummy_bot, sender_config)
        users = dummy_sender.load_users_from_csv(processed_file)
    except Exception as e:
        logger.error(f"Failed to load users: {str(e)}")
        return
    
    if not users:
        logger.warning("No valid users found in processed leads")
        return
    
    # Load unified message tracker to check which users have already been messaged
    from src.utils.message_tracker import MessageTracker
    unified_tracker = MessageTracker(
        tracking_file=unified_tracking_file,
        daily_limit=config.get('daily_message_limit', 100),
        timezone_name=timezone_name,
        account_username="system"  # Dummy account for loading data
    )
    
    already_messaged = unified_tracker.get_sent_usernames()
    logger.info(f"📊 Users already messaged by all accounts: {len(already_messaged)}")
    
    # Filter out users who have already been messaged
    available_users = [user for user in users 
                      if user['instagram_username'].lower().strip() not in already_messaged]
    logger.info(f"📊 Available users to message: {len(available_users)}")
    
    if not available_users:
        logger.info("✅ All users have already been messaged!")
        return
        
    # Prepare per-account state with enhanced break tracking
    account_states = []
    for acc in accounts:
        username = acc['username']
        user_agent = acc.get('user_agent')
        proxy = acc.get('proxy', '')
        password = account_passwords[username]
        cookies_path = f"config/instagram_cookies_{username}.pkl"
        
        acc_config = sender_config.copy()
        acc_config['daily_message_limit'] = config.get('daily_message_limit', 100)
        acc_config['messages_per_batch'] = config.get('messages_per_batch', 50)
        acc_config['batch_pause_minutes'] = config.get('batch_pause_minutes', 60)
        acc_config['timezone'] = timezone_name
        acc_config['username'] = username
        acc_config['cookies_path'] = cookies_path
        acc_config['tracking_file'] = unified_tracking_file
        acc_config['proxy'] = proxy
        
        # Initialize message tracker for this account to check break status
        account_tracker = MessageTracker(
            tracking_file=unified_tracking_file,
            daily_limit=acc_config['daily_message_limit'],
            timezone_name=timezone_name,
            account_username=username
        )
        
        # Check if account is on break and when it will be available
        next_available = account_tracker.get_next_available_time()
        messages_sent_today = account_tracker.get_today_message_count(username)
        daily_limit_reached = messages_sent_today >= acc_config['daily_message_limit']
        
        account_states.append({
            'username': username,
            'user_agent': user_agent,
            'password': password,
            'cookies_path': cookies_path,
            'acc_config': acc_config,
            'next_available': next_available,
            'done_for_day': daily_limit_reached,
            'messages_sent_today': messages_sent_today,
            'messages_in_current_batch': 0,
            'tracker': account_tracker,
            'bot_instance': None,  # Will store the bot instance when logged in
        })
        
        # Log account status with timezone-aware comparison
        current_time = get_timezone_aware_now(timezone_name)
        current_time_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
        
        if daily_limit_reached:
            logger.info(f"🚫 Account {username}: Daily limit reached ({messages_sent_today}/{acc_config['daily_message_limit']})")
        elif next_available > current_time_naive:
            remaining_break = next_available - current_time_naive
            logger.info(f"⏸️ Account {username}: On break for {remaining_break.total_seconds()//60:.0f} more minutes")
        else:
            logger.info(f"✅ Account {username}: Ready to send messages ({messages_sent_today}/{acc_config['daily_message_limit']} sent today)")

    total_messages_sent = 0
    user_index = 0  # Track position in available_users list
    
    # Main messaging loop - continue until all accounts are done or all users processed
    while any(not s['done_for_day'] for s in account_states) and user_index < len(available_users):
        # Find available accounts (not done for day and not on break)
        current_time = get_timezone_aware_now(timezone_name)
        current_time_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
        
        available_accounts = [
            s for s in account_states 
            if not s['done_for_day'] and s['next_available'] <= current_time_naive
        ]
        
        if not available_accounts:
            # All accounts are either done or on break
            active_accounts = [s for s in account_states if not s['done_for_day']]
            if not active_accounts:
                logger.info("🎉 All accounts have reached their daily limits!")
                break
                
            # Find the soonest available account
            soonest = min([s['next_available'] for s in active_accounts])
            sleep_seconds = max(1, int((soonest - current_time_naive).total_seconds()))
            
            logger.info(f"⏸️  All active accounts are on break. Waiting {sleep_seconds//60} min {sleep_seconds%60} sec for next available account...")
            time.sleep(min(sleep_seconds, 60))  # Sleep max 1 minute at a time for responsive logging
            continue
        
        # Select the account that has been waiting the longest (FIFO)
        selected_account = min(available_accounts, key=lambda x: x['next_available'])
        username = selected_account['username']
        
        logger.info(f"\n--- Using account: {username} ---")
        logger.info(f"Account stats: {selected_account['messages_sent_today']}/{selected_account['acc_config']['daily_message_limit']} daily, "
                   f"Batch: {selected_account['messages_in_current_batch']}/{selected_account['acc_config']['messages_per_batch']}")
        
        # Login if not already logged in
        if selected_account['bot_instance'] is None:
            try:
                logger.info(f"🔑 Logging into {username}...")
                bot = InstagramBot(
                    username=username,
                    password=selected_account['password'],
                    headless=config.get('headless_mode', False),
                    user_agent=selected_account['user_agent'],
                    cookies_path=selected_account['cookies_path'],
                    proxy=selected_account['acc_config']['proxy']
                )
                
                bot.setup_driver()
                if not bot.login():
                    logger.error(f"❌ Instagram login failed for {username}")
                    selected_account['done_for_day'] = True
                    continue
                    
                logger.info(f"✅ Successfully logged into Instagram as {username}")
                selected_account['bot_instance'] = bot
                
                # Wait after login
                logger.info(f"⏳ Waiting 30 seconds after login...")
                time.sleep(30)
                
            except Exception as e:
                logger.error(f"❌ Login failed for {username}: {str(e)}")
                selected_account['done_for_day'] = True
                continue
        
        bot = selected_account['bot_instance']
        
        # Create message sender
        try:
            sender = MessageSender(bot, selected_account['acc_config'])
            sender.message_tracker = selected_account['tracker']
            
            # Send messages in this batch
            batch_size = selected_account['acc_config']['messages_per_batch']
            messages_sent_in_batch = 0
            
            logger.info(f"📤 Starting batch for {username} (target: {batch_size} messages)")
            
            # Send messages until batch is complete or daily limit reached
            while (messages_sent_in_batch < batch_size and 
                   user_index < len(available_users) and 
                   selected_account['messages_sent_today'] < selected_account['acc_config']['daily_message_limit']):
                
                if user_index >= len(available_users):
                    logger.info("📝 No more users to message")
                    break
                
                user = available_users[user_index]
                username_to_message = user['instagram_username']
                
                # Double-check if this user can still be messaged
                if not sender.message_tracker.can_send_message(username_to_message):
                    logger.debug(f"Skipping {username_to_message} - already messaged or limit reached")
                    user_index += 1
                    continue
                
                # Send the message
                logger.info(f"📨 Sending message to {username_to_message} using {username}")
                result = bot.send_message(username_to_message, sender.food_page_message)
                
                if result is True:
                    sender.message_tracker.record_message_sent(username_to_message, sender.food_page_message, "sent")
                    messages_sent_in_batch += 1
                    selected_account['messages_sent_today'] += 1
                    selected_account['messages_in_current_batch'] += 1
                    total_messages_sent += 1
                    logger.info(f"✅ Message sent to {username_to_message} by {username}")
                    
                elif result == 'unknown':
                    logger.info(f"⚠️ Unknown user {username_to_message}, skipping...")
                    
                else:
                    sender.message_tracker.record_message_sent(username_to_message, sender.food_page_message, "failed")
                    logger.warning(f"❌ Failed to send message to {username_to_message} by {username}")
                
                user_index += 1
                
                # Small delay between messages
                time.sleep(2)
            
            # Update account state after batch
            logger.info(f"📊 Batch complete for {username}: {messages_sent_in_batch} messages sent. "
                       f"Daily total: {selected_account['messages_sent_today']}/{selected_account['acc_config']['daily_message_limit']}")
            
            # Check if daily limit reached
            if selected_account['messages_sent_today'] >= selected_account['acc_config']['daily_message_limit']:
                logger.info(f"🎯 Daily limit reached for {username}. Account done for today.")
                selected_account['done_for_day'] = True
                # Close bot instance
                if selected_account['bot_instance']:
                    selected_account['bot_instance'].close()
                    selected_account['bot_instance'] = None
                    
            elif messages_sent_in_batch > 0:  # Only start break if we actually sent messages
                # Start break period using timezone-aware datetime
                batch_pause_minutes = selected_account['acc_config']['batch_pause_minutes']
                current_time = get_timezone_aware_now(timezone_name)
                current_time_naive = current_time.replace(tzinfo=None) if current_time.tzinfo else current_time
                break_end_time = current_time_naive + timedelta(minutes=batch_pause_minutes)
                selected_account['next_available'] = break_end_time
                selected_account['messages_in_current_batch'] = 0
                
                # Record break in tracker
                selected_account['tracker'].record_break_start(batch_pause_minutes)
                
                logger.info(f"⏸️ {username} starting {batch_pause_minutes}-minute break until {break_end_time.strftime('%H:%M:%S')} ({timezone_name})")
                
                # Close bot instance to free resources during break
                if selected_account['bot_instance']:
                    selected_account['bot_instance'].close()
                    selected_account['bot_instance'] = None
            
        except Exception as e:
            logger.error(f"❌ Error during messaging for {username}: {str(e)}")
            selected_account['done_for_day'] = True
            if selected_account['bot_instance']:
                try:
                    selected_account['bot_instance'].close()
                except:
                    pass
                selected_account['bot_instance'] = None
        
        # Show updated statistics
        try:
            updated_stats = MessageTracker.get_total_messages_all_accounts(unified_tracking_file)
            logger.info(f"📊 [UNIFIED] Total messages sent: {updated_stats['total_messages']}")
            logger.info(f"📊 [UNIFIED] Today overall: {updated_stats['today_overall']}")
            for acc, count in updated_stats['today_by_account'].items():
                logger.info(f"📊 [UNIFIED] {acc}: {count} today")
        except Exception as e:
            logger.warning(f"Could not load updated stats: {e}")
    
    # Clean up any remaining bot instances
    for state in account_states:
        if state['bot_instance']:
            try:
                state['bot_instance'].close()
            except:
                pass
    
    # Final summary
    try:
        final_stats = MessageTracker.get_total_messages_all_accounts(unified_tracking_file)
        logger.info(f"\n🎉 Multi-account messaging completed!")
        logger.info(f"📊 Final Statistics:")
        logger.info(f"   • Total messages (all time): {final_stats['total_messages']}")
        logger.info(f"   • Messages sent today: {final_stats['today_overall']}")
        logger.info(f"   • Users processed: {user_index}/{len(available_users)}")
        
        for account, count in final_stats['today_by_account'].items():
            total_by_account = final_stats['account_breakdown'].get(account, 0)
            logger.info(f"   • {account}: {count} today, {total_by_account} total")
    except Exception as e:
        logger.error(f"Could not generate final stats: {e}")


def full_workflow_mode():
    """Run complete workflow: process leads then send messages"""
    logger.info("Starting full workflow mode...")
    
    # Step 1: Process leads
    logger.info("🔄 Step 1: Processing leads...")
    process_leads_mode()
    
    # Step 2: Send messages
    logger.info("🔄 Step 2: Sending messages...")
    send_messages_mode_multi_account()
    
    logger.info("✅ Full workflow completed!")


def generate_report_mode():
    """Generate analytics report using unified tracking data"""
    logger.info("Starting report generation...")
    
    # Use unified tracking file for analytics
    unified_tracking_file = "data/unified_message_tracking.json"
    
    if not os.path.exists(unified_tracking_file):
        logger.error(f"Unified tracking file not found: {unified_tracking_file}")
        logger.info("Please run message sending first to generate tracking data")
        return
    
    try:
        # Load unified tracking data
        from src.utils.message_tracker import MessageTracker
        stats = MessageTracker.get_total_messages_all_accounts(unified_tracking_file)
        
        # Generate report
        report_data = {
            'total_messages_sent': stats['total_messages'],
            'messages_today': stats['today_overall'],
            'account_breakdown': stats['account_breakdown'],
            'today_by_account': stats['today_by_account'],
            'report_generated': datetime.now().isoformat(),
            'timezone': config.get('timezone', 'UTC')
        }
        
        # Save report
        report_file = config.get('report_file', 'data/analytics_report.json')
        os.makedirs(os.path.dirname(report_file), exist_ok=True)
        
        import json
        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        logger.info(f"✅ Report generated and saved to: {report_file}")
        
        # Display summary
        logger.info("📊 Report Summary:")
        logger.info(f"   • Total messages sent (all time): {stats['total_messages']}")
        logger.info(f"   • Messages sent today: {stats['today_overall']}")
        logger.info(f"   • Active accounts: {len(stats['account_breakdown'])}")
        
        for account, total_count in stats['account_breakdown'].items():
            today_count = stats['today_by_account'].get(account, 0)
            logger.info(f"   • {account}: {today_count} today, {total_count} total")
            
    except Exception as e:
        logger.error(f"❌ Report generation failed: {str(e)}")


def show_stats_mode():
    """Show current statistics from unified tracking"""
    logger.info("📊 Current Statistics from Unified Tracking:")
    
    unified_tracking_file = "data/unified_message_tracking.json"
    
    if not os.path.exists(unified_tracking_file):
        logger.warning("No unified tracking file found. No messages have been sent yet.")
        return
    
    try:
        from src.utils.message_tracker import MessageTracker
        stats = MessageTracker.get_total_messages_all_accounts(unified_tracking_file)
        
        logger.info(f"📈 Overall Statistics:")
        logger.info(f"   • Total messages sent: {stats['total_messages']}")
        logger.info(f"   • Messages sent today: {stats['today_overall']}")
        logger.info(f"   • Active accounts: {len(stats['account_breakdown'])}")
        
        if stats['account_breakdown']:
            logger.info(f"\n📊 Breakdown by Account:")
            for account, total_count in stats['account_breakdown'].items():
                today_count = stats['today_by_account'].get(account, 0)
                logger.info(f"   • {account}:")
                logger.info(f"     - Today: {today_count} messages")
                logger.info(f"     - Total: {total_count} messages")
        
        # Show daily limits info if available
        daily_limit = config.get('daily_message_limit', 100)
        timezone_name = config.get('timezone', 'UTC')
        logger.info(f"\n⚙️ Configuration:")
        logger.info(f"   • Daily limit per account: {daily_limit}")
        logger.info(f"   • Total daily capacity: {daily_limit * len(config.get('accounts', []))}")
        logger.info(f"   • Timezone: {timezone_name}")
        
    except Exception as e:
        logger.error(f"❌ Failed to load statistics: {str(e)}")


def main():
    """Main application entry point"""
    parser = argparse.ArgumentParser(description="Instagram Bot - Automated Outreach for Food Pages")
    parser.add_argument(
        "--mode",
        choices=["process", "send", "send-multi", "full", "full-multi", "report", "stats"],
        default="full",
        help="Operation mode (default: full). Use 'send-multi' or 'full-multi' for bandwidth-optimized multi-window mode"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    # Load environment variables
    load_dotenv()
    
    # Validate required environment variables
    required_vars = ['GEMINI_API_KEY']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.info("Please check your .env file")
        return
    
    # Create necessary directories
    os.makedirs("data", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # Show initial stats for context
    if args.mode in ["send", "full", "stats"]:
        logger.info("📊 Loading current statistics...")
        show_stats_mode()
        logger.info("")  # Add spacing
    
    # Run selected mode
    try:
        if args.mode == "process":
            process_leads_mode()
        elif args.mode == "send":
            send_messages_mode_multi_account()
        elif args.mode == "send-multi":
            send_messages_mode_multi_window()
        elif args.mode == "full":
            process_leads_mode()
            send_messages_mode_multi_account()
        elif args.mode == "full-multi":
            process_leads_mode()
            send_messages_mode_multi_window()
        elif args.mode == "report":
            generate_report_mode()
        elif args.mode == "stats":
            show_stats_mode()
    except KeyboardInterrupt:
        logger.info("🛑 Operation cancelled by user")
    except Exception as e:
        logger.error(f"❌ Unexpected error: {str(e)}")


if __name__ == "__main__":
    main()