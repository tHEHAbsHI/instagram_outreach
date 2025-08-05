#!/usr/bin/env python3
"""
Migration Script: Convert separate message tracking files to unified format
"""

import os
import json
import glob
from datetime import datetime
from loguru import logger


def migrate_to_unified_tracking():
    """Migrate existing separate tracking files to unified format"""
    
    logger.info("🔄 Starting migration to unified message tracking...")
    
    # Define paths
    data_dir = "data"
    unified_file = os.path.join(data_dir, "unified_message_tracking.json")
    backup_dir = os.path.join(data_dir, "backup_tracking_files")
    
    # Create backup directory
    os.makedirs(backup_dir, exist_ok=True)
    
    # Find all existing tracking files
    tracking_pattern = os.path.join(data_dir, "message_tracking_*.json")
    existing_files = glob.glob(tracking_pattern)
    
    if not existing_files:
        logger.info("No existing tracking files found. Creating new unified tracking file.")
        create_empty_unified_tracking(unified_file)
        return
    
    logger.info(f"Found {len(existing_files)} existing tracking files:")
    for file in existing_files:
        logger.info(f"  • {os.path.basename(file)}")
    
    # Initialize unified data structure
    unified_data = {
        'sent_messages': [],
        'daily_counts': {
            'overall': {},
            'by_account': {}
        },
        'last_reset': datetime.now().date().isoformat(),
        'timezone': 'UTC'
    }
    
    total_migrated = 0
    account_stats = {}
    
    # Process each existing tracking file
    for file_path in existing_files:
        try:
            # Extract account name from filename
            filename = os.path.basename(file_path)
            if filename.startswith("message_tracking_") and filename.endswith(".json"):
                account_name = filename[17:-5]  # Remove "message_tracking_" and ".json"
            else:
                account_name = "unknown"
            
            logger.info(f"Processing {filename} for account: {account_name}")
            
            # Load existing data
            with open(file_path, 'r') as f:
                old_data = json.load(f)
            
            # Migrate messages
            old_messages = old_data.get('sent_messages', [])
            for msg in old_messages:
                # Add account information to message
                migrated_msg = msg.copy()
                migrated_msg['sent_by_account'] = account_name
                
                # Ensure required fields exist
                if 'username' not in migrated_msg:
                    migrated_msg['username'] = ''
                if 'sent_date' not in migrated_msg:
                    migrated_msg['sent_date'] = datetime.now().date().isoformat()
                if 'sent_timestamp' not in migrated_msg:
                    migrated_msg['sent_timestamp'] = datetime.now().isoformat()
                if 'status' not in migrated_msg:
                    migrated_msg['status'] = 'sent'
                
                unified_data['sent_messages'].append(migrated_msg)
            
            # Migrate daily counts
            old_daily_counts = old_data.get('daily_counts', {})
            if account_name not in unified_data['daily_counts']['by_account']:
                unified_data['daily_counts']['by_account'][account_name] = {}
            
            for date, count in old_daily_counts.items():
                # Add to account-specific counts
                unified_data['daily_counts']['by_account'][account_name][date] = count
                
                # Add to overall counts
                if date not in unified_data['daily_counts']['overall']:
                    unified_data['daily_counts']['overall'][date] = 0
                unified_data['daily_counts']['overall'][date] += count
            
            account_stats[account_name] = len(old_messages)
            total_migrated += len(old_messages)
            
            # Backup original file
            backup_path = os.path.join(backup_dir, filename)
            os.rename(file_path, backup_path)
            logger.info(f"  ✅ Migrated {len(old_messages)} messages, backed up to {backup_path}")
            
        except Exception as e:
            logger.error(f"  ❌ Failed to migrate {filename}: {str(e)}")
            continue
    
    # Save unified tracking file
    try:
        with open(unified_file, 'w') as f:
            json.dump(unified_data, f, indent=2)
        
        logger.info(f"✅ Migration completed successfully!")
        logger.info(f"📊 Migration Summary:")
        logger.info(f"   • Total messages migrated: {total_migrated}")
        logger.info(f"   • Accounts processed: {len(account_stats)}")
        logger.info(f"   • Unified file created: {unified_file}")
        logger.info(f"   • Original files backed up to: {backup_dir}")
        
        logger.info(f"📈 Messages by Account:")
        for account, count in account_stats.items():
            logger.info(f"   • {account}: {count} messages")
        
        logger.info(f"\n🎯 Next Steps:")
        logger.info(f"1. Update your MessageSender class to use the new unified tracking")
        logger.info(f"2. Test the new system with a small batch")
        logger.info(f"3. If everything works, you can delete the backup files")
        
    except Exception as e:
        logger.error(f"❌ Failed to save unified tracking file: {str(e)}")


def create_empty_unified_tracking(unified_file):
    """Create an empty unified tracking file"""
    empty_data = {
        'sent_messages': [],
        'daily_counts': {
            'overall': {},
            'by_account': {}
        },
        'last_reset': datetime.now().date().isoformat(),
        'timezone': 'UTC'
    }
    
    with open(unified_file, 'w') as f:
        json.dump(empty_data, f, indent=2)
    
    logger.info(f"✅ Created empty unified tracking file: {unified_file}")


def validate_unified_tracking():
    """Validate the unified tracking file structure"""
    unified_file = "data/unified_message_tracking.json"
    
    if not os.path.exists(unified_file):
        logger.error(f"Unified tracking file not found: {unified_file}")
        return False
    
    try:
        with open(unified_file, 'r') as f:
            data = json.load(f)
        
        # Check required fields
        required_fields = ['sent_messages', 'daily_counts', 'last_reset', 'timezone']
        for field in required_fields:
            if field not in data:
                logger.error(f"Missing required field: {field}")
                return False
        
        # Check daily_counts structure
        daily_counts = data['daily_counts']
        if 'overall' not in daily_counts or 'by_account' not in daily_counts:
            logger.error("Invalid daily_counts structure")
            return False
        
        # Validate messages
        messages = data['sent_messages']
        logger.info(f"📊 Validation Results:")
        logger.info(f"   • Total messages: {len(messages)}")
        
        # Count by account
        account_counts = {}
        for msg in messages:
            account = msg.get('sent_by_account', 'unknown')
            account_counts[account] = account_counts.get(account, 0) + 1
        
        logger.info(f"   • Accounts: {len(account_counts)}")
        for account, count in account_counts.items():
            logger.info(f"     - {account}: {count} messages")
        
        # Check for duplicate usernames
        usernames = [msg.get('username', '').lower().strip() for msg in messages]
        unique_usernames = set(usernames)
        duplicates = len(usernames) - len(unique_usernames)
        
        if duplicates > 0:
            logger.warning(f"   ⚠️ Found {duplicates} duplicate usernames")
        else:
            logger.info(f"   ✅ No duplicate usernames found")
        
        logger.info(f"✅ Unified tracking file is valid!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Validation failed: {str(e)}")
        return False


def main():
    """Main migration function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate to unified message tracking")
    parser.add_argument(
        "--action",
        choices=["migrate", "validate", "create"],
        default="migrate",
        help="Action to perform (default: migrate)"
    )
    
    args = parser.parse_args()
    
    # Setup basic logging
    import sys
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO"
    )
    
    if args.action == "migrate":
        migrate_to_unified_tracking()
    elif args.action == "validate":
        validate_unified_tracking()
    elif args.action == "create":
        create_empty_unified_tracking("data/unified_message_tracking.json")


if __name__ == "__main__":
    import sys
    main()