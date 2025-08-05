"""
Configuration utility for managing application settings
"""

import os
import yaml
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from loguru import logger


class Config:
    """Configuration manager for the Instagram bot"""
    
    def __init__(self, env_file: str = ".env", config_file: str = "config/config.yaml"):
        self.env_file = env_file
        self.config_file = config_file
        self.config = {}
        self._load_environment()
        self._load_yaml_config()
        self._load_defaults()
    
    def _load_environment(self) -> None:
        """Load environment variables from .env file"""
        try:
            load_dotenv(self.env_file)
            logger.info(f"Loaded environment from {self.env_file}")
        except Exception as e:
            logger.warning(f"Failed to load {self.env_file}: {str(e)}")
    
    def _load_yaml_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    yaml_config = yaml.safe_load(f)
                    if yaml_config:
                        self.config.update(yaml_config)
                        logger.info(f"Loaded configuration from {self.config_file}")
                    else:
                        logger.warning(f"Empty or invalid YAML file: {self.config_file}")
            else:
                logger.warning(f"Config file not found: {self.config_file}")
        except Exception as e:
            logger.error(f"Failed to load YAML config: {str(e)}")
    
    def _load_defaults(self) -> None:
        """Load default configuration values (overrides YAML with env vars)"""
        # Environment variables take precedence over YAML
        env_overrides = {
            # Instagram Credentials
            'instagram_username': os.getenv('INSTAGRAM_USERNAME'),
            'instagram_password': os.getenv('INSTAGRAM_PASSWORD'),
            
            # Gemini AI API
            'gemini_api_key': os.getenv('GEMINI_API_KEY'),
            
            # Bot Configuration
            'bot_delay_min': int(os.getenv('BOT_DELAY_MIN', self.config.get('delay_min', 60))),
            'bot_delay_max': int(os.getenv('BOT_DELAY_MAX', self.config.get('delay_max', 180))),
            'max_messages_per_day': int(os.getenv('MAX_MESSAGES_PER_DAY', self.config.get('daily_message_limit', 100))),
            'max_messages_per_hour': int(os.getenv('MAX_MESSAGES_PER_HOUR', 10)),
            
            # File Paths
            'raw_leads_dir': os.getenv('RAW_LEADS_DIR', 'data/raw_leads'),
            'processed_leads_dir': os.getenv('PROCESSED_LEADS_DIR', 'data/processed_leads'),
            'analytics_dir': os.getenv('ANALYTICS_DIR', 'data/analytics'),
            'config_dir': os.getenv('CONFIG_DIR', 'data/config'),
            'logs_dir': os.getenv('LOGS_DIR', 'logs'),
            
            # Logging
            'log_level': os.getenv('LOG_LEVEL', self.config.get('log_level', 'INFO')),
            'log_file': os.getenv('LOG_FILE', self.config.get('log_file', 'logs/instagram_bot.log')),
            
            # Additional Settings
            'headless_mode': os.getenv('HEADLESS_MODE', str(self.config.get('headless', False))).lower() == 'true',
            'enable_notifications': os.getenv('ENABLE_NOTIFICATIONS', 'true').lower() == 'true',
            'save_screenshots': os.getenv('SAVE_SCREENSHOTS', 'false').lower() == 'true'
        }
        
        # Update config with environment overrides
        for key, value in env_overrides.items():
            if value is not None:
                self.config[key] = value
        
        logger.info("Configuration loaded with defaults and environment overrides")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value
        
        Args:
            key: Configuration key
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value
        
        Args:
            key: Configuration key
            value: Configuration value
        """
        self.config[key] = value
        logger.debug(f"Set config {key} = {value}")
    
    def validate_required(self, required_keys: list) -> bool:
        """
        Validate that required configuration keys are present
        
        Args:
            required_keys: List of required configuration keys
            
        Returns:
            True if all required keys are present, False otherwise
        """
        missing_keys = []
        
        for key in required_keys:
            if not self.get(key):
                missing_keys.append(key)
        
        if missing_keys:
            logger.error(f"Missing required configuration keys: {missing_keys}")
            return False
        
        logger.info("All required configuration keys are present")
        return True
    
    def get_instagram_config(self) -> Dict[str, Any]:
        """
        Get Instagram-specific configuration
        
        Returns:
            Dictionary with Instagram configuration
        """
        return {
            'username': self.get('instagram_username'),
            'password': self.get('instagram_password'),
            'headless_mode': self.get('headless_mode'),
            'delay_min': self.get('bot_delay_min'),
            'delay_max': self.get('bot_delay_max'),
            'max_messages_per_day': self.get('max_messages_per_day'),
            'max_messages_per_hour': self.get('max_messages_per_hour')
        }
    
    def get_gemini_config(self) -> Dict[str, Any]:
        """
        Get Gemini AI-specific configuration
        
        Returns:
            Dictionary with Gemini configuration
        """
        return {
            'api_key': self.get('gemini_api_key')
        }
    
    def get_file_paths(self) -> Dict[str, str]:
        """
        Get file path configuration
        
        Returns:
            Dictionary with file paths
        """
        return {
            'raw_leads_dir': self.get('raw_leads_dir'),
            'processed_leads_dir': self.get('processed_leads_dir'),
            'analytics_dir': self.get('analytics_dir'),
            'config_dir': self.get('config_dir'),
            'logs_dir': self.get('logs_dir'),
            'log_file': self.get('log_file')
        }
    
    def print_config(self) -> None:
        """Print current configuration (excluding sensitive data)"""
        safe_config = self.config.copy()
        
        # Hide sensitive information
        if safe_config.get('instagram_password'):
            safe_config['instagram_password'] = '***'
        if safe_config.get('gemini_api_key'):
            safe_config['gemini_api_key'] = '***'
        
        logger.info("Current configuration:")
        for key, value in safe_config.items():
            logger.info(f"  {key}: {value}")


# Global configuration instance
config = Config() 