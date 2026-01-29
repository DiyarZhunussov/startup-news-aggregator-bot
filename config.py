"""
An improved version of the bot with configuration via environment variables
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Loading environment variables
load_dotenv()


class Config:
    """Application Configuration Class"""
    
    # Telegram
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'YOUR_TOKEN')
    
    # Timezone
    TIMEZONE = os.getenv('TIMEZONE', 'Asia/Almaty')
    
    # Mailing time
    DIGEST_HOUR = int(os.getenv('DIGEST_HOUR', '9'))
    DIGEST_MINUTE = int(os.getenv('DIGEST_MINUTE', '0'))
    
    # Number of news items
    TOP_NEWS_COUNT = int(os.getenv('TOP_NEWS_COUNT', '5'))
    
    # Storage
    STORAGE_FILE = Path(os.getenv('STORAGE_FILE', '/home/claude/processed_news.json'))
    
    # HTTP settings
    HTTP_TIMEOUT = int(os.getenv('HTTP_TIMEOUT', '15'))
    MAX_ARTICLES_PER_SOURCE = int(os.getenv('MAX_ARTICLES_PER_SOURCE', '15'))
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    @classmethod
    def validate(cls):
        """Configuration validation"""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN is not installed!")
        
        if cls.DIGEST_HOUR < 0 or cls.DIGEST_HOUR > 23:
            raise ValueError("DIGEST_HOUR must be between 0 and 23")
        
        if cls.DIGEST_MINUTE < 0 or cls.DIGEST_MINUTE > 59:
            raise ValueError("DIGEST_MINUTE must be between 0 and 59")
        
        return True


# Export configuration
__all__ = ['Config']