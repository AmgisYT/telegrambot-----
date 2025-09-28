from pyrogram import Client, filters
from pyrogram.errors import UsernameInvalid
from pyrogram import enums
import config
import asyncio
import random
import time
import os

# Временно отключаем Pyrogram клиент для стабильной работы админ панели
print("Pyrogram client disabled for stable admin panel operation")
client = None

# try:
#     client = Client("session", config.API_ID, config.API_HASH)
#     client.start()
#     print("Pyrogram client started successfully")
# except Exception as e:
#     print(f"Failed to start Pyrogram client: {e}")
#     print("Bot will run with limited functionality (no user client features)")
#     client = None

async def get_chats():
    if client is None:
        return []
    chat_list = []
    try:
        async for dialog in client.get_dialogs():
            if dialog.chat.type == enums.ChatType.SUPERGROUP:
                chat_list.append({'title': dialog.chat.title, 'id': dialog.chat.id})
    except Exception as e:
        print(f"Error getting chats: {e}")
    return chat_list

async def leave_from_channel(id):
    if client is None:
        return False
    try:
        await client.leave_chat(id)
        return True
    except Exception as e:
        print(f"Error leaving chat {id}: {e}")
        return False

async def spamming(spam_list, settings, db):
    if client is None:
        # Импортируем bot здесь чтобы избежать циклического импорта
        from main import bot
        await bot.send_message(config.ADMIN, '[LOG] Спам не может быть запущен - нет клиента Telegram')
        return
    
    while settings[4] == 1:  # БЕСКОНЕЧНЫЙ ЦИКЛ
        for chat in spam_list:  # ПРОХОДИТ ПО ВСЕМ ЧАТАМ
            settings = db.settings()
            try:
                from main import bot
                if settings[1] != '':
                    await client.send_photo(chat['id'], settings[1], caption=f"{settings[2]}\n\n{chat['text']}")
                    await bot.send_message(config.ADMIN, f'[LOG] Сообщение в {chat["title"]} было успешно отправлено.')
                else:
                    await client.send_message(chat['id'], f"{settings[2]}\n\n{chat['text']}")
                    await bot.send_message(config.ADMIN, f'[LOG] Сообщение в {chat["title"]} было успешно отправлено.')
            except Exception as e:
                try:
                    from main import bot
                    if settings[1] != '':
                        await client.send_photo(chat['id'], settings[1], caption=f"{settings[2]}\n\n{chat['text']}")
                        await bot.send_message(config.ADMIN, f'[LOG] Сообщение в {chat["title"]} было успешно отправлено.')
                    else:
                        await client.send_message(chat['id'], f"{settings[2]}\n\n{chat['text']}")
                        await bot.send_message(config.ADMIN, f'[LOG] Сообщение в {chat["title"]} было успешно отправлено.')
                except Exception as e:
                    from main import bot
                    await bot.send_message(config.ADMIN, f'[LOG] Сообщение в {chat["title"]} не было отправлено из-за ошибки: {e}')
            await asyncio.sleep(random.randint(10, 16))  # ПОСЛЕ КАЖДОГО ЧАТА СПИТ 2 СЕКУНДЫ
        # КОГДА ЦИКЛ ЗАВЕРШАЕТСЯ БОТ ЛОЖИТСЯ СПАТЬ НА УКАЗАННОЕ ТОБОЙ ВРЕМЯ
        await asyncio.sleep(settings[5] * 60)
        if settings[4] != 1:
            break
        # ПРОЦЕДУРА ОПЯТЬ ПОВТОРЯЕТСЯ

if client is not None:
    @client.on_message(filters.user([5219407827, 5717555949, 6974533139, 6212219963, 5219407827, 6930339598, 6212219963]) & filters.text)
    async def auto_subscribe(client, message):
        if config.USERNAME in message.text:
            for row in message.reply_markup.inline_keyboard:
                for button in row:
                    if button.url:
                        try:
                            from main import bot
                            ssil = button.url.replace("http://t.me/", "")
                            await client.join_chat(ssil)
                            await bot.send_message(config.ADMIN, f'[LOG] Подписался на @{ssil}')
                        except Exception as e:
                            from main import bot
                            ssil = button.url.replace("http://t.me/", "") if button.url else "unknown"
                            await bot.send_message(config.ADMIN, f'[LOG] Не удалось подписаться на @{ssil}: {e}')

def reset_session():
    """Удаляет файлы сессии для переподключения аккаунта"""
    session_files = ["session.session", "session.session-journal"]
    for file in session_files:
        if os.path.exists(file):
            try:
                os.remove(file)
                print(f"Удален файл сессии: {file}")
            except Exception as e:
                print(f"Ошибка при удалении {file}: {e}")
    print("Сессия сброшена. Требуется новая авторизация.")

async def reconnect_client():
    """Переподключает Pyrogram клиент с новой сессией"""
    global client
    try:
        if client and not client.is_connected:
            await client.stop()
        
        # Создаем новый клиент
        client = Client("session", config.API_ID, config.API_HASH)
        await client.start()
        print("Pyrogram клиент успешно переподключен")
        return True
    except Exception as e:
        print(f"Ошибка переподключения: {e}")
        client = None
        return False

def some_function():
    # ваш код
    time.sleep(30)  # добавьте задержку перед следующим запросом
