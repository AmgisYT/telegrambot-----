import os

# #BOT:
# Проверяем наличие обязательных переменных окружения
required_env = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_API_ID", "TELEGRAM_API_HASH", "CRYPTO_BOT_TOKEN"]
missing_env = [key for key in required_env if not os.getenv(key)]

if missing_env:
    print(f"❌ ОШИБКА: Не установлены переменные окружения: {', '.join(missing_env)}")
    print("Для безопасности используйте переменные окружения вместо захардкоженных значений!")

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "7043428444:AAGyBEzIWKoFx1DlKigDjizZA3K7Lufuvus") # ТОКЕН БОТА
ADMIN = int(os.getenv("TELEGRAM_ADMIN_ID", "1776959318")) # ИД АДМИНА, узнать свой айди - @get_any_telegram_id_bot
USERNAME = os.getenv("TELEGRAM_USERNAME", "") # НЕ ОБЯЗАТЕЛЬНО

DIR = "" # Путь к файлу, если нужно

#USER: # https://my.telegram.org/auth
API_ID = int(os.getenv("TELEGRAM_API_ID", "27499643"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "45c1f3fd54a139d8d5480703ecf58059")

# Crypto Bot API
CRYPTO_BOT_TOKEN = os.getenv("CRYPTO_BOT_TOKEN", "464817:AApQ3Sflk7OzK5SgoritseM6WeLHl8qS3Uv")