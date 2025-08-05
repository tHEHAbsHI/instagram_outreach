#!/usr/bin/env python3
"""
Check daily message statistics and limits
"""

import sys
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.utils.message_tracker import MessageTracker
from src.utils.config import config


def check_daily_stats():
    """Check and display daily message statistics"""
    
    # Load environment variables
    load_dotenv()
    
    # Initialize message tracker
    daily_limit = config.get('daily_message_limit', 100)
    timezone_name = config.get('timezone', 'UTC')
    tracker = MessageTracker(daily_limit=daily_limit, timezone_name=timezone_name)
    
    # Get daily stats
    stats = tracker.get_daily_stats()
    
    print("📊 Daily Message Statistics")
    print("=" * 40)
    print(f"📅 Date: {stats['today_date']} ({stats['timezone']} timezone)")
    print(f"📤 Messages sent today: {stats['today_count']}")
    print(f"🎯 Daily limit: {stats['daily_limit']}")
    print(f"📈 Remaining today: {stats['remaining_today']}")
    print(f"📋 Total messages sent (all time): {stats['total_sent']}")
    
    if stats['remaining_today'] == 0:
        print("\n⚠️  Daily limit reached! No more messages can be sent today.")
    elif stats['remaining_today'] <= 10:
        print(f"\n⚠️  Only {stats['remaining_today']} messages remaining today!")
    else:
        print(f"\n✅ {stats['remaining_today']} messages remaining today.")
    
    # Show recent messages
    sent_messages = tracker.sent_messages.get('sent_messages', [])
    if sent_messages:
        print(f"\n📝 Recent messages sent today:")
        today_messages = [msg for msg in sent_messages if msg.get('sent_date') == stats['today_date']]
        for msg in today_messages[-5:]:  # Show last 5 messages
            status_emoji = "✅" if msg.get('status') == 'sent' else "❌"
            print(f"  {status_emoji} @{msg.get('username')} - {msg.get('status')}")


def set_daily_limit(new_limit: int):
    """Set a new daily message limit"""
    
    # Load environment variables
    load_dotenv()
    
    # Initialize message tracker
    tracker = MessageTracker()
    
    # Set new limit
    tracker.set_daily_limit(new_limit)
    
    print(f"✅ Daily message limit updated to {new_limit}")
    
    # Show updated stats
    check_daily_stats()


def export_history():
    """Export message history to CSV"""
    
    # Load environment variables
    load_dotenv()
    
    # Initialize message tracker
    tracker = MessageTracker()
    
    # Export history
    output_file = tracker.export_to_csv()
    
    if output_file:
        print(f"✅ Message history exported to: {output_file}")
    else:
        print("❌ No message history to export")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Check Instagram Bot Message Statistics")
    parser.add_argument("--action", choices=["stats", "limit", "export"], default="stats",
                       help="Action to perform (default: stats)")
    parser.add_argument("--limit", type=int, help="New daily limit (use with --action limit)")
    
    args = parser.parse_args()
    
    if args.action == "stats":
        check_daily_stats()
    elif args.action == "limit":
        if args.limit is None:
            print("❌ Please provide a new limit with --limit <number>")
        else:
            set_daily_limit(args.limit)
    elif args.action == "export":
        export_history() 