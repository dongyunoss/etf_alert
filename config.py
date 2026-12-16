import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

NEW_LISTING_DAYS = int(os.getenv("NEW_LISTING_DAYS", "1"))

SCHEDULE_HOUR = int(os.getenv("SCHEDULE_HOUR", "9"))
SCHEDULE_MINUTE = int(os.getenv("SCHEDULE_MINUTE", "0"))

DB_PATH = os.getenv("DB_PATH", "etf_alert.db")

# 텔레그램 폴링 타임아웃 (초)
POLLING_TIMEOUT = int(os.getenv("POLLING_TIMEOUT", "30"))
