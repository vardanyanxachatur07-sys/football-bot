import os
from dotenv import load_dotenv

load_dotenv()

# ─── Твой Telegram Bot Token ───────────────────────────────────────────────────
# Получи его у @BotFather в Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# ─── Часовой пояс ─────────────────────────────────────────────────────────────
# Список часовых поясов: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones
# Примеры: "Europe/Moscow", "Asia/Yerevan", "Europe/London", "America/New_York"
TIMEZONE = os.getenv("TIMEZONE", "Asia/Yerevan")

# ─── Файл базы данных ─────────────────────────────────────────────────────────
DATABASE_FILE = os.getenv("DATABASE_FILE", "football_matches.db")
