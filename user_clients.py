import asyncio
import config
from pyrogram import Client
import json
import os
from datetime import datetime

class UserClientManager:
    """Менеджер индивидуальных Pyrogram клиентов для каждого пользователя"""
    
    def __init__(self):
        self.active_clients = {}  # user_id: client
        self.pending_auth = {}   # user_id: auth_data
        
    async def create_client_for_user(self, user_id, phone_number):
        """Создает новый клиент для пользователя"""
        try:
            # Создаем уникальную сессию для пользователя
            session_name = f"user_{user_id}_{phone_number.replace('+', '').replace(' ', '')}"
            
            client = Client(
                name=session_name,
                api_id=config.API_ID,
                api_hash=config.API_HASH,
                phone_number=phone_number,
                workdir="./sessions"  # Папка для сессий
            )
            
            # Создаем папку для сессий если не существует
            os.makedirs("./sessions", exist_ok=True)
            
            await client.connect()
            
            # Сохраняем в активных клиентах
            self.active_clients[user_id] = client
            
            return client
            
        except Exception as e:
            print(f"Ошибка создания клиента для пользователя {user_id}: {e}")
            return None
    
    async def send_code(self, user_id, phone_number):
        """Отправляет код авторизации через индивидуальный клиент"""
        try:
            client = await self.create_client_for_user(user_id, phone_number)
            if not client:
                return None
            
            # Отправляем код
            sent_code = await client.send_code(phone_number)
            
            # Сохраняем данные авторизации
            self.pending_auth[user_id] = {
                'phone_number': phone_number,
                'phone_code_hash': sent_code.phone_code_hash,
                'client': client,
                'timestamp': datetime.now()
            }
            
            return sent_code
            
        except Exception as e:
            print(f"Ошибка отправки кода для {user_id}: {e}")
            # Очищаем клиент при ошибке
            if user_id in self.active_clients:
                try:
                    await self.active_clients[user_id].disconnect()
                except:
                    pass
                del self.active_clients[user_id]
            return None
    
    async def verify_code(self, user_id, code):
        """Проверяет код и завершает авторизацию"""
        try:
            if user_id not in self.pending_auth:
                return None, "Сессия авторизации не найдена"
            
            auth_data = self.pending_auth[user_id]
            client = auth_data['client']
            phone_number = auth_data['phone_number']
            phone_code_hash = auth_data['phone_code_hash']
            
            # Авторизуемся с кодом
            signed_in = await client.sign_in(phone_number, phone_code_hash, code)
            
            if signed_in:
                # Получаем информацию о пользователе
                me = await client.get_me()
                
                # Получаем session данные
                session_string = await client.export_session_string()
                
                # Сохраняем в активных клиентах
                self.active_clients[user_id] = client
                
                # Очищаем pending авторизацию
                del self.pending_auth[user_id]
                
                return {
                    'session_string': session_string,
                    'phone_number': phone_number,
                    'user_info': me,
                    'account_name': f"{me.first_name} {me.last_name or ''}".strip()
                }, None
            else:
                return None, "Не удалось авторизоваться"
                
        except Exception as e:
            error_msg = str(e)
            print(f"Ошибка проверки кода для {user_id}: {error_msg}")
            
            # Очищаем данные при ошибке
            if user_id in self.pending_auth:
                try:
                    await self.pending_auth[user_id]['client'].disconnect()
                except:
                    pass
                del self.pending_auth[user_id]
            
            if user_id in self.active_clients:
                try:
                    await self.active_clients[user_id].disconnect()
                except:
                    pass
                del self.active_clients[user_id]
            
            return None, f"Ошибка авторизации: {error_msg}"
    
    async def get_client_for_user(self, user_id):
        """Получает активный клиент пользователя, загружает из базы при необходимости"""
        # Проверяем есть ли клиент уже в памяти
        if user_id in self.active_clients:
            return self.active_clients[user_id]
        
        # Если нет в памяти, пытаемся загрузить из базы данных
        try:
            from sqliter import DBConnection
            db = DBConnection()
            
            # Получаем выбранный аккаунт пользователя
            selected_account = db.get_selected_account(user_id)
            print(f"Поиск клиента для пользователя {user_id}: {selected_account is not None}")
            
            if selected_account:  # Метод уже фильтрует по is_active=1 и is_selected=1
                # get_selected_account возвращает: (id, phone_number, session_data, account_name)
                account_id = selected_account[0]
                phone = selected_account[1] 
                session_data = selected_account[2]
                name = selected_account[3]
                
                if session_data:
                    # Загружаем клиент из сессии
                    client = await self.load_client_from_session(user_id, session_data, phone)
                    if client:
                        print(f"Клиент для пользователя {user_id} успешно загружен из базы данных")
                        return client
                    else:
                        print(f"Не удалось загрузить клиент для пользователя {user_id} из сессии")
                else:
                    print(f"У пользователя {user_id} нет данных сессии")
            else:
                print(f"У пользователя {user_id} нет активного выбранного аккаунта")
                
        except Exception as e:
            print(f"Ошибка при загрузке клиента из базы для пользователя {user_id}: {e}")
        
        return None
    
    async def load_client_from_session(self, user_id, session_string, phone_number):
        """Загружает клиент из сохраненной сессии"""
        try:
            session_name = f"user_{user_id}_{phone_number.replace('+', '').replace(' ', '')}"
            
            client = Client(
                name=session_name,
                api_id=config.API_ID,
                api_hash=config.API_HASH,
                session_string=session_string,
                workdir="./sessions"
            )
            
            await client.start()
            
            # Проверяем что клиент работает
            me = await client.get_me()
            if me:
                self.active_clients[user_id] = client
                return client
            else:
                await client.stop()
                return None
                
        except Exception as e:
            print(f"Ошибка загрузки клиента для {user_id}: {e}")
            return None
    
    async def disconnect_user(self, user_id):
        """Отключает клиент пользователя"""
        if user_id in self.active_clients:
            try:
                await self.active_clients[user_id].stop()
            except:
                pass
            del self.active_clients[user_id]
        
        if user_id in self.pending_auth:
            try:
                await self.pending_auth[user_id]['client'].disconnect()
            except:
                pass
            del self.pending_auth[user_id]
    
    async def send_message_to_chat(self, user_id, chat_id, message_text, photo_file_id=None, video_file_id=None):
        """Отправляет сообщение в чат через клиент пользователя с поддержкой file_id"""
        try:
            if user_id not in self.active_clients:
                return False, "Клиент пользователя не найден"
            
            client = self.active_clients[user_id]
            
            # Детальное логирование перед отправкой
            print(f"🚀 Отправка в чат {chat_id} для пользователя {user_id}")
            print(f"📝 Текст: {message_text[:50]}{'...' if len(message_text) > 50 else ''}")
            print(f"📸 Фото file_id: {photo_file_id if photo_file_id else 'Нет'}")
            print(f"🎥 Видео file_id: {video_file_id if video_file_id else 'Нет'}")
            
            # Попытка отправки с медиа (если есть)
            try:
                if photo_file_id and photo_file_id.strip():
                    print(f"📸 Пытаемся отправить фото с file_id: {photo_file_id}")
                    await client.send_photo(chat_id, photo_file_id, caption=message_text)
                    print("✅ Фото отправлено успешно!")
                    return True, "Сообщение с фото отправлено успешно"
                elif video_file_id and video_file_id.strip():
                    print(f"🎥 Пытаемся отправить видео с file_id: {video_file_id}")
                    await client.send_video(chat_id, video_file_id, caption=message_text)
                    print("✅ Видео отправлено успешно!")
                    return True, "Сообщение с видео отправлено успешно"
                else:
                    print("📝 Отправляем только текстовое сообщение")
                    await client.send_message(chat_id, message_text)
                    print("✅ Текст отправлен успешно!")
                    return True, "Текстовое сообщение отправлено успешно"
            except Exception as media_error:
                # Если медиа не удалось отправить, пробуем отправить только текст
                print(f"❌ Ошибка отправки медиа для пользователя {user_id}: {media_error}")
                print(f"🔄 Пытаемся отправить только текст...")
                
                try:
                    await client.send_message(chat_id, message_text)
                    print("✅ Резервный текст отправлен успешно!")
                    return True, f"Текст отправлен (медиа не удалось: {str(media_error)[:50]}...)"
                except Exception as text_error:
                    print(f"❌ Не удалось отправить даже текст: {text_error}")
                    return False, f"Не удалось отправить ни медиа, ни текст: {str(text_error)}"
            
        except Exception as e:
            error_msg = str(e)
            print(f"🚨 Критическая ошибка отправки сообщения для пользователя {user_id} в чат {chat_id}: {error_msg}")
            return False, f"Ошибка отправки: {error_msg}"
    
    async def get_user_chats(self, user_id):
        """Получает список чатов пользователя"""
        try:
            if user_id not in self.active_clients:
                return []
            
            client = self.active_clients[user_id]
            chats = []
            
            async for dialog in client.get_dialogs():
                if dialog.chat.type.name in ['SUPERGROUP', 'GROUP']:
                    chats.append({
                        'id': dialog.chat.id,
                        'title': dialog.chat.title,
                        'type': dialog.chat.type.name
                    })
            
            return chats
            
        except Exception as e:
            print(f"Ошибка получения чатов для пользователя {user_id}: {e}")
            return []
    
    async def resolve_chat_from_link(self, user_id, chat_input):
        """Резолвит чат из ссылки или username - работает без активного клиента"""
        try:
            # Очищаем input от лишних символов
            chat_input = chat_input.strip()
            
            # Парсим различные форматы ввода
            if chat_input.startswith("https://t.me/"):
                # Ссылка вида https://t.me/channel_name
                username = chat_input.replace("https://t.me/", "").split("?")[0]
            elif chat_input.startswith("@"):
                # Username вида @channel_name
                username = chat_input[1:]  # Убираем @
            elif chat_input.startswith("t.me/"):
                # Ссылка вида t.me/channel_name
                username = chat_input.replace("t.me/", "").split("?")[0]
            else:
                # Просто username без @
                username = chat_input
            
            # Валидация username
            if not username or len(username) < 3:
                return False, "Слишком короткое название чата", None, None
                
            if not username.replace('_', '').replace('-', '').isalnum():
                return False, "Недопустимые символы в названии чата", None, None
            
            print(f"Парсинг чата: {username}")
            
            # Проверяем есть ли активный клиент для полной проверки
            if user_id in self.active_clients:
                try:
                    client = self.active_clients[user_id]
                    chat = await client.get_chat(username)
                    chat_id = chat.id
                    chat_title = chat.title or chat.first_name or username
                    
                    print(f"Чат найден через клиент: ID={chat_id}, название={chat_title}")
                    return True, "Чат найден и проверен успешно", chat_id, chat_title
                    
                except Exception as resolve_error:
                    print(f"Ошибка проверки чата через клиент {username}: {resolve_error}")
                    # Продолжаем с базовым добавлением
            
            # Базовое добавление без проверки клиента
            # Создаем псевдо-ID из username (будет заменен при первой отправке)
            pseudo_chat_id = f"@{username}"
            chat_title = f"@{username}"
            
            print(f"Добавляем чат без проверки клиента: {pseudo_chat_id}")
            return True, "Чат добавлен (проверка при отправке)", pseudo_chat_id, chat_title
                
        except Exception as e:
            error_msg = str(e)
            print(f"Ошибка резолвинга чата для пользователя {user_id}: {error_msg}")
            return False, f"Ошибка парсинга: {error_msg[:100]}", None, None

# Глобальный экземпляр менеджера
user_client_manager = UserClientManager()