from aiogram import Bot, Dispatcher, executor, types
from aiogram.dispatcher import FSMContext
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.middlewares.logging import LoggingMiddleware
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

import html
import asyncio
import os
import config, user
from sqliter import DBConnection
from crypto_bot import crypto_api
from user_clients import user_client_manager
from datetime import datetime

loop = asyncio.get_event_loop()
bot = Bot(token=config.TOKEN, loop=loop, parse_mode="HTML")
dp = Dispatcher(bot, storage=MemoryStorage())
dp.middleware.setup(LoggingMiddleware())
db = DBConnection()

async def start_personal_spam(user_id):
    """Запускает персональную ПАКЕТНУЮ рассылку для пользователя с детальным логированием"""
    try:
        # Получаем персональные настройки пользователя
        user_settings = db.get_user_settings(user_id)
        post_text, post_photo, post_video, delay_minutes, spam_mode_enabled = user_settings
        
        if not spam_mode_enabled:
            await bot.send_message(user_id, '❌ Спам-режим не активен')
            return
        
        # Получаем ТОЛЬКО ВЫБРАННЫЕ чаты пользователя
        channels = db.get_selected_chats_only(user_id)
        if not channels:
            await bot.send_message(
                user_id, 
                '❌ <b>Нет выбранных чатов для рассылки</b>\n\n'
                '💡 Перейдите в "💬 Доступные чаты" и выберите чаты для рассылки',
                parse_mode='HTML'
            )
            return
        
        # Отправляем начальное уведомление
        await bot.send_message(
            user_id,
            f'🚀 <b>Начинаем ПАКЕТНУЮ рассылку!</b>\n\n'
            f'📊 Чатов: {len(channels)}\n'
            f'⏱ Интервал между раундами: {delay_minutes} мин\n'
            f'📝 Пост подготовлен к отправке\n\n'
            f'📋 <b>Новая логика:</b>\n'
            f'• ⚡ Отправка во ВСЕ чаты моментально\n'
            f'• ⏰ Пауза {delay_minutes} минут между раундами\n'
            f'• 🔄 Циклическая отправка каждые {delay_minutes} минут',
            parse_mode='HTML'
        )
        
        # Глобальные счетчики
        round_number = 0
        total_successful = 0
        total_failed = 0
        
        # Основной цикл рассылки
        while spam_mode_enabled:
            # Проверяем актуальные настройки пользователя
            current_settings = db.get_user_settings(user_id)
            post_text, post_photo, post_video, delay_minutes, spam_mode_enabled = current_settings
            
            if not spam_mode_enabled:
                break
            
            round_number += 1
            round_successful = 0
            round_failed = 0
            
            # Уведомляем о начале нового раунда
            round_timestamp = datetime.now().strftime("%H:%M:%S")
            await bot.send_message(
                user_id,
                f'🎯 <b>РАУНД {round_number} НАЧАТ [{round_timestamp}]</b>\n\n'
                f'⚡ Отправляем во все {len(channels)} чатов одновременно...',
                parse_mode='HTML'
            )
            
            # ПАКЕТНАЯ отправка - создаем все задачи сразу
            send_tasks = []
            
            for channel in channels:
                channel_id = channel[0]
                additional_text = channel[1] if channel[1] else ""
                
                # Формируем финальный текст сообщения
                final_message = f"{post_text}\n\n{additional_text}".strip()
                
                # Создаем задачу для асинхронной отправки с медиа файлами
                task = asyncio.create_task(
                    user_client_manager.send_message_to_chat(
                        user_id, 
                        channel_id, 
                        final_message,
                        post_photo if post_photo else None,
                        post_video if post_video else None
                    )
                )
                send_tasks.append((task, channel_id, final_message))
            
            # Ждем завершения ВСЕХ отправок
            results = await asyncio.gather(*[task for task, _, _ in send_tasks], return_exceptions=True)
            
            # Обрабатываем результаты и логируем
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            for i, (result, (_, channel_id, message)) in enumerate(zip(results, send_tasks)):
                if isinstance(result, Exception):
                    # Обработка исключения
                    round_failed += 1
                    total_failed += 1
                    error_msg = str(result)
                    
                    # Специальная обработка PEER_ID_INVALID
                    if "PEER_ID_INVALID" in error_msg:
                        error_msg = "Чат недоступен (не состоите в нем)"
                    
                    log_message = (
                        f'❌ <b>[{timestamp}] Ошибка #{round_failed}</b>\n'
                        f'📍 Чат: <code>{html.escape(str(channel_id))}</code>\n'
                        f'🔥 Причина: {html.escape(error_msg[:100])}'
                    )
                else:
                    # Результат от функции send_message_to_chat
                    success, result_msg = result
                    if success:
                        round_successful += 1
                        total_successful += 1
                        
                        log_message = (
                            f'✅ <b>[{timestamp}] Успех #{round_successful}</b>\n'
                            f'📍 Чат: <code>{html.escape(str(channel_id))}</code>\n'
                            f'📝 Отправлено: {html.escape(message[:50])}...'
                        )
                    else:
                        round_failed += 1
                        total_failed += 1
                        
                        # Специальная обработка PEER_ID_INVALID
                        if "PEER_ID_INVALID" in result_msg:
                            result_msg = "Чат недоступен (не состоите в нем)"
                        
                        log_message = (
                            f'❌ <b>[{timestamp}] Ошибка #{round_failed}</b>\n'
                            f'📍 Чат: <code>{html.escape(str(channel_id))}</code>\n'
                            f'🔥 Причина: {html.escape(result_msg[:100])}'
                        )
                
                # Отправляем лог пользователю
                try:
                    await bot.send_message(user_id, log_message, parse_mode='HTML')
                except Exception:
                    # Fallback на простой текст если HTML не работает
                    simple_log = f"[{timestamp}] {'✅' if (not isinstance(result, Exception) and result[0]) else '❌'} Чат {channel_id}"
                    try:
                        await bot.send_message(user_id, simple_log)
                    except:
                        pass  # Игнорируем ошибки логирования
            
            # Статистика завершенного раунда
            await bot.send_message(
                user_id,
                f'📊 <b>РАУНД {round_number} ЗАВЕРШЕН</b>\n\n'
                f'⚡ <b>Этот раунд:</b>\n'
                f'✅ Успешно: {round_successful}\n'
                f'❌ Ошибок: {round_failed}\n\n'
                f'🏆 <b>Всего за сессию:</b>\n'
                f'✅ Успешно: {total_successful}\n'
                f'❌ Ошибок: {total_failed}\n\n'
                f'⏰ Следующий раунд через {delay_minutes} минут...',
                parse_mode='HTML'
            )
            
            # Проверяем, не остановлен ли спам перед ожиданием
            current_settings = db.get_user_settings(user_id)
            if not current_settings[4]:  # spam_mode_enabled
                await bot.send_message(
                    user_id,
                    f'⏹ <b>Рассылка остановлена пользователем</b>\n\n'
                    f'📊 <b>Финальная статистика:</b>\n'
                    f'🎯 Раундов: {round_number}\n'
                    f'✅ Успешно: {total_successful}\n'
                    f'❌ Ошибок: {total_failed}',
                    parse_mode='HTML'
                )
                return
            
            # ЕДИНСТВЕННАЯ ЗАДЕРЖКА - между раундами
            if spam_mode_enabled:
                await asyncio.sleep(delay_minutes * 60)
        
        # Финальное уведомление об остановке
        await bot.send_message(
            user_id,
            f'🏁 <b>Рассылка полностью завершена</b>\n\n'
            f'📊 <b>Итоговая статистика:</b>\n'
            f'✅ Успешно отправлено: {total_successful}\n'
            f'❌ Ошибок: {total_failed}\n\n'
            f'💡 Спасибо за использование нашего бота!',
            parse_mode='HTML'
        )
        
    except Exception as e:
        await bot.send_message(
            user_id,
            f'🚨 <b>Критическая ошибка рассылки</b>\n\n'
            f'Ошибка: {str(e)}\n'
            f'Рассылка остановлена автоматически',
            parse_mode='HTML'
        )
        print(f"Критическая ошибка в персональной рассылке для {user_id}: {e}")

# Состояния для админ панели
class AdminStates(StatesGroup):
    waiting_username = State()
    waiting_plan_selection = State() 
    waiting_confirmation = State()
    
    # Состояния для отзыва подписки
    waiting_revoke_username = State()
    waiting_revoke_confirmation = State()

# Хранилище данных для выдачи подписок
admin_temp_data = {}

def check_subscription(user_id):
    """Проверяет подписку пользователя"""
    if db.is_admin(user_id):
        return True
    return db.has_active_subscription(user_id)

def welcome_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.row(types.KeyboardButton('📤 Запустить спам'), types.KeyboardButton('📝 Пост'))
    keyboard.row(types.KeyboardButton('💬 Доступные чаты'), types.KeyboardButton('🕒 Интервал'))
    keyboard.row(types.KeyboardButton('💡 Информация'), types.KeyboardButton('🔄 Аккаунт'))
    keyboard.row(types.KeyboardButton('🌐 Mini App'))
    return keyboard

def subscription_keyboard():
    """Клавиатура для покупки подписок"""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.row(types.KeyboardButton('💳 Купить подписку'), types.KeyboardButton('📊 Моя подписка'))
    keyboard.row(types.KeyboardButton('💬 Поддержка'), types.KeyboardButton('🌐 Mini App'))
    return keyboard

def mini_app_keyboard():
    """Создает inline клавиатуру с кнопкой Mini App"""
    keyboard = InlineKeyboardMarkup()
    # URL домена Replit для Mini App
    webapp_url = f"https://{os.getenv('REPLIT_DOMAINS', '7660b81b-8bfd-4747-a05f-ee20eebdf8fc-00-2bc5zpha2m9nc.janeway.replit.dev')}"
    webapp_button = InlineKeyboardButton(
        text="🚀 Открыть Mini App",
        web_app=WebAppInfo(url=webapp_url)
    )
    keyboard.add(webapp_button)
    return keyboard

@dp.message_handler(commands=['start'])
async def process_start_command(m: types.Message):
    # Регистрируем/обновляем пользователя в базе данных
    db.add_user(
        user_id=m.from_user.id,
        username=m.from_user.username,
        first_name=m.from_user.first_name,
        last_name=m.from_user.last_name
    )
    
    # Обновляем активность
    db.update_last_activity(m.from_user.id)
    
    if db.is_admin(m.from_user.id):
        # Админская панель
        admin_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        admin_keyboard.row(types.KeyboardButton('📤 Запустить спам'), types.KeyboardButton('📝 Пост'))
        admin_keyboard.row(types.KeyboardButton('💬 Доступные чаты'), types.KeyboardButton('🕒 Интервал'))
        admin_keyboard.row(types.KeyboardButton('💡 Информация'), types.KeyboardButton('🔄 Аккаунт'))
        admin_keyboard.row(types.KeyboardButton('👑 Админ панель'), types.KeyboardButton('🌐 Mini App'))
        
        await bot.send_message(
            m.chat.id,
            "<b>👋 Добро пожаловать, Админ!</b>\n\n"
            "• BLANT Autoposter 3.8\n"
            "• Версия скрипта: 4.1.0 build\n\n"
            "🔑 У вас есть полный доступ ко всем функциям",
            reply_markup=admin_keyboard
        )
        
        # Отправляем Mini App кнопку для админа
        await bot.send_message(
            m.chat.id,
            "🚀 <b>Новинка!</b> Теперь доступна веб-версия бота:\n\n"
            "📱 Удобный интерфейс в браузере\n"
            "🎨 Современный дизайн\n"
            "⚡ Все функции бота в одном месте",
            reply_markup=mini_app_keyboard()
        )
    elif check_subscription(m.from_user.id):
        # Обычный пользователь с подпиской
        await bot.send_message(
            m.chat.id,
            "<b>👋 Добро пожаловать в BLANT Autoposter!</b>\n\n"
            "✅ У вас есть активная подписка\n"
            "Воспользуйтесь клавиатурой ниже для управления",
            reply_markup=welcome_keyboard()
        )
        
        # Отправляем Mini App кнопку для пользователя с подпиской
        await bot.send_message(
            m.chat.id,
            "🚀 <b>Попробуйте новую веб-версию бота!</b>\n\n"
            "📱 Удобный интерфейс\n"
            "🎨 Современный дизайн\n"
            "⚡ Все функции доступны в браузере",
            reply_markup=mini_app_keyboard()
        )
    else:
        # Пользователь без подписки
        subscription = db.get_user_subscription(m.from_user.id)
        if subscription:
            # Подписка истекла
            await bot.send_message(
                m.chat.id,
                "<b>👋 Добро пожаловать в BLANT Autoposter!</b>\n\n"
                "❌ Ваша подписка истекла\n"
                "Для продолжения работы необходимо продлить подписку",
                reply_markup=subscription_keyboard()
            )
        else:
            # Новый пользователь
            await bot.send_message(
                m.chat.id,
                "<b>👋 Добро пожаловать в BLANT Autoposter!</b>\n\n"
                "💎 Для использования бота необходима подписка\n"
                "🚀 Получите доступ ко всем функциям автопостинга",
                reply_markup=subscription_keyboard()
            )
        
        # Отправляем Mini App кнопку для пользователя без подписки
        await bot.send_message(
            m.chat.id,
            "🌐 <b>Оцените новый интерфейс!</b>\n\n"
            "📱 Попробуйте веб-версию бота\n"
            "💳 Удобная покупка подписки\n"
            "🎯 Простое управление настройками",
            reply_markup=mini_app_keyboard()
        )

@dp.message_handler(lambda message: message.text == '🌐 Mini App')
async def open_mini_app(message: types.Message):
    """Открывает Mini App через WebApp кнопку"""
    await message.answer(
        "🚀 <b>Запускаем веб-версию бота!</b>\n\n"
        "📱 Нажмите кнопку ниже для открытия современного интерфейса:\n\n"
        "✨ Все функции бота\n"
        "🎨 Удобный дизайн\n"
        "⚡ Быстрая работа",
        reply_markup=mini_app_keyboard()
    )
        
@dp.message_handler(lambda message: message.text == '💡 Информация')
async def send_info(message: types.Message):
    # Проверяем подписку или админские права
    if not await check_access_and_respond(message):
        return
    
    await message.answer(
        "💾 <b>Version:</b> 4.1.0 build\n"
        "💿 <b>Last Update:</b> 25.09.2025\n\n"
        "☎️ <b>Технический отдел:</b> @qwertytonmil",
        parse_mode='HTML'
    )

class addition(StatesGroup):
    id = State()

class post(StatesGroup):
    text = State()

class time(StatesGroup):
    timeout = State()

class channel_time(StatesGroup):
    id = State()
    timeout = State()


class phone_auth(StatesGroup):
    phone_number = State()
    code = State()

class UserSettings(StatesGroup):
    """Состояния для персональных настроек пользователя"""
    edit_text = State()
    edit_media = State() 
    edit_delay = State()

class AddChats(StatesGroup):
    """Состояния для добавления чатов пользователем"""
    waiting_chat_input = State()

@dp.message_handler(state=addition.id)
async def input_additional_text(m: types.Message, state: FSMContext):
    try:
        async with state.proxy() as data:
            channel_id = data['channel_id']
            db.add_additional_text(channel_id, m.text)
            await bot.send_message(m.chat.id, f'☑️ Текст для данного чата был успешно обновлен!')
            await state.finish()
    except:
        await bot.send_message(m.chat.id, f'❌ Текст для данного чата не был обновлен!')

@dp.message_handler(state=post.text)
async def input_post_text(m: types.Message, state: FSMContext):
    db.change_text(m.text)
    await bot.send_message(m.chat.id, f'☑️ Текст для поста был обновлен.')
    await state.finish()

@dp.message_handler(state=time.timeout)
async def input_timeout(m: types.Message, state: FSMContext):
    try:
        if int(m.text) > 1:
            db.setTimeOut(m.text)
            await bot.send_message(m.chat.id, f'🕒 Интервал рассылки был успешно обновлен.')
        else:
            await bot.send_message(m.chat.id, f'❌ Введите число больше 1.')
    except:
        await bot.send_message(m.chat.id, f'❌ Введите число.')
    await state.finish()

@dp.message_handler(state=channel_time.timeout)
async def input_channel_timeout(m: types.Message, state: FSMContext):
    try:
        if int(m.text) > 1:
            async with state.proxy() as data:
                channel_id = data['channel_id']
                db.set_channel_timeout(channel_id, int(m.text))
                await bot.send_message(m.chat.id, f'🕒️ Интервал рассылки для этого чата был успешно обновлен.')
        else:
            await bot.send_message(m.chat.id, f'❌ Введите число больше 1.')
    except:
        await bot.send_message(m.chat.id, f'❌ Введите число.')
    await state.finish()

# Обработчики состояний админ панели
@dp.message_handler(state=AdminStates.waiting_username)
async def input_username_for_grant(m: types.Message, state: FSMContext):
    if not db.is_admin(m.from_user.id):
        await state.finish()
        return
    
    username = m.text.strip().replace('@', '')
    
    # Ищем пользователя по username
    user = db.c.execute('SELECT user_id, first_name, last_name, username FROM USERS WHERE username = ?', (username,)).fetchone()
    
    if not user:
        await bot.send_message(
            m.chat.id, 
            f"❌ Пользователь с username @{username} не найден в базе данных.\n\n"
            f"Возможно пользователь еще не запускал бота."
        )
        await state.finish()
        return
    
    # Сохраняем данные пользователя
    admin_temp_data[m.from_user.id] = {
        'username': username,
        'user_id': user[0],
        'user_name': f"{user[1]} {user[2] or ''}".strip()
    }
    
    # Показываем планы подписок
    plans = db.get_subscription_plans()
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    
    for plan_id, name, duration_days, price_usd, description in plans:
        keyboard.row(types.InlineKeyboardButton(
            text=f"🎁 {name} - ${price_usd}",
            callback_data=f"grant_plan:{plan_id}"
        ))
    
    keyboard.row(types.InlineKeyboardButton("❌ Отменить", callback_data="cancel_grant"))
    
    await bot.send_message(
        m.chat.id,
        f"<b>🎁 Выдача подписки</b>\n\n"
        f"👤 Пользователь: @{username}\n"
        f"📛 Имя: {admin_temp_data[m.from_user.id]['user_name']}\n"
        f"🆔 ID: {user[0]}\n\n"
        f"📦 Выберите план подписки:",
        reply_markup=keyboard
    )
    await state.finish()

@dp.message_handler(state=AdminStates.waiting_revoke_username)
async def input_username_for_revoke(m: types.Message, state: FSMContext):
    if not db.is_admin(m.from_user.id):
        await state.finish()
        return
    
    search_term = m.text.strip()
    
    # Ищем пользователя по username или ID
    user = db.find_user_by_username_or_id(search_term)
    
    if not user:
        await bot.send_message(
            m.chat.id, 
            f"❌ Пользователь не найден по запросу: {search_term}\n\n"
            f"Убедитесь что:\n"
            f"• Username указан правильно\n"
            f"• ID введен корректно\n"
            f"• Пользователь запускал бота"
        )
        await state.finish()
        return
    
    user_id, username, first_name, last_name = user
    
    # Проверяем есть ли у пользователя активная подписка
    subscription = db.get_user_subscription(user_id)
    if not subscription:
        await bot.send_message(
            m.chat.id,
            f"❌ У пользователя нет активной подписки\n\n"
            f"👤 Пользователь: @{username or 'без username'}\n"
            f"📛 Имя: {first_name} {last_name or ''}\n"
            f"🆔 ID: {user_id}"
        )
        await state.finish()
        return
    
    # Сохраняем данные для подтверждения
    admin_temp_data[m.from_user.id] = {
        'revoke_user_id': user_id,
        'revoke_username': username,
        'revoke_user_name': f"{first_name} {last_name or ''}".strip(),
        'subscription_plan': subscription[8],  # название плана
        'subscription_id': subscription[0]
    }
    
    # Создаем клавиатуру подтверждения
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(
        types.InlineKeyboardButton("✅ Да, отозвать", callback_data="confirm_revoke"),
        types.InlineKeyboardButton("❌ Отменить", callback_data="cancel_revoke")
    )
    
    await bot.send_message(
        m.chat.id,
        f"<b>⚠️ Подтверждение отзыва подписки</b>\n\n"
        f"👤 Пользователь: @{username or 'без username'}\n"
        f"📛 Имя: {admin_temp_data[m.from_user.id]['revoke_user_name']}\n"
        f"🆔 ID: {user_id}\n"
        f"📦 Активный план: {subscription[8]}\n\n"
        f"❗️ <b>Вы уверены что хотите отозвать подписку?</b>\n"
        f"Это действие нельзя отменить!",
        reply_markup=keyboard,
        parse_mode='HTML'
    )
    await state.finish()

@dp.message_handler(state=phone_auth.phone_number)
async def input_phone_number(m: types.Message, state: FSMContext):
    phone_number = m.text.strip()
    
    # Проверяем формат номера
    if not phone_number.startswith('+') and not phone_number.startswith('8') and not phone_number.startswith('7'):
        await bot.send_message(m.chat.id, '❌ Введите номер в формате +1234567890 или 81234567890')
        return
    
    try:
        from user_clients import user_client_manager
        
        await bot.send_message(m.chat.id, '⏳ Создание клиента и отправка кода...')
        
        # Отправляем код через индивидуальный клиент
        sent_code = await user_client_manager.send_code(m.from_user.id, phone_number)
        
        if sent_code:
            await bot.send_message(
                m.chat.id,
                '📱 <b>Код отправлен!</b>\n\n'
                f'Код подтверждения отправлен на номер {phone_number}\n'
                'Введите полученный код:',
                parse_mode='HTML'
            )
            await phone_auth.code.set()
        else:
            await bot.send_message(m.chat.id, '❌ Не удалось отправить код. Проверьте номер телефона.')
            await state.finish()
        
    except Exception as e:
        await bot.send_message(m.chat.id, f'❌ Ошибка отправки кода: {e}')
        await state.finish()

@dp.message_handler(state=phone_auth.code)
async def input_phone_code(m: types.Message, state: FSMContext):
    code = m.text.strip()
    
    try:
        from user_clients import user_client_manager
        
        await bot.send_message(m.chat.id, '⏳ Проверка кода и завершение авторизации...')
        
        # Проверяем код через индивидуальный клиент
        result, error = await user_client_manager.verify_code(m.from_user.id, code)
        
        if result:
            # Сохраняем аккаунт в базу данных
            account_id = db.add_user_account(
                user_id=m.from_user.id,
                phone_number=result['phone_number'],
                session_data=result['session_string'],
                account_name=result['account_name']
            )
            
            # Выбираем этот аккаунт как активный
            db.select_account(m.from_user.id, account_id)
            
            user_info = result['user_info']
            
            await bot.send_message(
                m.chat.id,
                f'✅ <b>Аккаунт успешно подключен!</b>\n\n'
                f'👤 Имя: {user_info.first_name} {user_info.last_name or ""}\n'
                f'📱 Username: @{user_info.username or "нет"}\n'
                f'🆔 ID: {user_info.id}\n\n'
                f'🎉 Аккаунт добавлен в ваш список и выбран для рассылки!',
                parse_mode='HTML'
            )
            
        else:
            if 'PHONE_CODE_INVALID' in str(error):
                await bot.send_message(m.chat.id, '❌ Неверный код. Попробуйте еще раз.')
                return
            elif 'SESSION_PASSWORD_NEEDED' in str(error):
                await bot.send_message(
                    m.chat.id,
                    '🔐 <b>Требуется двухфакторная аутентификация</b>\n\n'
                    'У вас включена двухфакторная аутентификация.\n'
                    'К сожалению, пока не поддерживается.\n'
                    'Отключите 2FA и попробуйте снова.',
                    parse_mode='HTML'
                )
                await state.finish()
                return
            else:
                await bot.send_message(m.chat.id, f'❌ Ошибка авторизации: {error}')
        
    except Exception as e:
        await bot.send_message(m.chat.id, f'❌ Критическая ошибка: {e}')
    
    await state.finish()

# Обработчики персональных настроек пользователя
@dp.message_handler(state=UserSettings.edit_text)
async def edit_user_post_text(m: types.Message, state: FSMContext):
    """Обрабатывает ввод нового текста поста пользователя"""
    new_text = m.text.strip()
    
    if len(new_text) < 5:
        await bot.send_message(m.chat.id, '❌ Текст слишком короткий. Минимум 5 символов.')
        return
    
    if len(new_text) > 4000:
        await bot.send_message(m.chat.id, '❌ Текст слишком длинный. Максимум 4000 символов.')
        return
    
    # Обновляем персональный текст поста
    db.update_user_post_text(m.from_user.id, new_text)
    
    await bot.send_message(
        m.chat.id,
        f'✅ <b>Текст поста обновлен!</b>\n\n'
        f'Ваш новый текст:\n<i>{new_text[:200]}{"..." if len(new_text) > 200 else ""}</i>',
        parse_mode='HTML'
    )
    await state.finish()

@dp.message_handler(content_types=['photo', 'video'], state=UserSettings.edit_media)
async def edit_user_post_media(m: types.Message, state: FSMContext):
    """Обрабатывает загрузку медиа файлов пользователя"""
    try:
        import os
        os.makedirs('media', exist_ok=True)
        
        async with state.proxy() as data:
            media_type = data.get('media_type', 'photo')
        
        if media_type == 'photo' and m.photo:
            # Получаем файл фото наибольшего размера
            file_id = m.photo[-1].file_id
            file_info = await bot.get_file(file_id)
            
            # Сохраняем локально для совместимости с Pyrogram
            file_path = f"media/user_{m.from_user.id}_photo.jpg"
            await bot.download_file(file_info.file_path, file_path)
            
            # Сохраняем локальный путь в базу данных
            db.update_user_post_media(m.from_user.id, post_photo=file_path, post_video='')
            await bot.send_message(
                m.chat.id,
                '✅ <b>Фото успешно обновлено!</b>\n\n'
                '📸 Файл сохранен локально для рассылки через Pyrogram\n'
                'Теперь это фото будет использоваться в ваших постах.',
                parse_mode='HTML'
            )
        elif media_type == 'video' and m.video:
            # Получаем файл видео
            file_id = m.video.file_id
            file_info = await bot.get_file(file_id)
            
            # Сохраняем локально для совместимости с Pyrogram
            file_path = f"media/user_{m.from_user.id}_video.mp4"
            await bot.download_file(file_info.file_path, file_path)
            
            # Сохраняем локальный путь в базу данных
            db.update_user_post_media(m.from_user.id, post_photo='', post_video=file_path)
            await bot.send_message(
                m.chat.id,
                '✅ <b>Видео успешно обновлено!</b>\n\n'
                '🎥 Файл сохранен локально для рассылки через Pyrogram\n'
                'Теперь это видео будет использоваться в ваших постах.',
                parse_mode='HTML'
            )
        else:
            await bot.send_message(
                m.chat.id,
                '❌ Неподходящий тип файла. Отправьте фото или видео в зависимости от выбранного типа.'
            )
            return
            
    except Exception as e:
        await bot.send_message(m.chat.id, f'❌ Ошибка при сохранении медиа: {e}')
    
    await state.finish()

@dp.message_handler(state=UserSettings.edit_delay)
async def edit_user_delay(m: types.Message, state: FSMContext):
    """Обрабатывает ввод задержки рассылки"""
    try:
        delay_minutes = int(m.text.strip())
        
        if delay_minutes < 1:
            await bot.send_message(m.chat.id, '❌ Задержка должна быть не менее 1 минуты.')
            return
        
        if delay_minutes > 1440:  # 24 часа
            await bot.send_message(m.chat.id, '❌ Задержка не может быть больше 1440 минут (24 часа).')
            return
        
        # Обновляем задержку пользователя
        db.update_user_delay(m.from_user.id, delay_minutes)
        
        await bot.send_message(
            m.chat.id,
            f'✅ <b>Задержка обновлена!</b>\n\n'
            f'🕒 Новая задержка между сообщениями: {delay_minutes} минут\n'
            f'📊 Настройка сохранена для вашего аккаунта!',
            parse_mode='HTML'
        )
        
    except ValueError:
        await bot.send_message(m.chat.id, '❌ Введите целое число (количество минут).')
    
    await state.finish()

@dp.message_handler(state=AddChats.waiting_chat_input)
async def add_chat_from_input(m: types.Message, state: FSMContext):
    """Обрабатывает ввод ссылки или username чата для добавления"""
    chat_input = m.text.strip()
    
    # Проверяем команды выхода
    if chat_input.lower() in ['стоп', 'готово', 'cancel', 'отмена']:
        selected_count = db.get_user_chats_count(m.from_user.id)
        await bot.send_message(
            m.chat.id,
            f'✅ <b>Добавление чатов завершено!</b>\n\n'
            f'📊 Итого выбрано чатов: {selected_count}\n\n'
            f'💡 Перейдите в "💬 Доступные чаты" для просмотра списка\n'
            f'🚀 Или запустите спам через "📤 Запустить спам"',
            parse_mode='HTML'
        )
        await state.finish()
        return
    
    # Проверяем длину ввода
    if len(chat_input) < 3:
        await bot.send_message(
            m.chat.id,
            '❌ <b>Слишком короткий ввод</b>\n\n'
            'Введите ссылку или username чата (минимум 3 символа)',
            parse_mode='HTML'
        )
        return
    
    try:
        await bot.send_message(m.chat.id, '🔍 Поиск чата...')
        
        # Резолвим чат через Pyrogram клиент
        success, message, chat_id, chat_title = await user_client_manager.resolve_chat_from_link(m.from_user.id, chat_input)
        
        if success:
            # Добавляем чат в базу данных
            added, add_message = db.add_user_chat(m.from_user.id, chat_id, chat_title)
            
            if added:
                selected_count = db.get_user_chats_count(m.from_user.id)
                await bot.send_message(
                    m.chat.id,
                    f'✅ <b>Чат добавлен успешно!</b>\n\n'
                    f'📝 Название: {chat_title}\n'
                    f'🆔 ID: <code>{chat_id}</code>\n'
                    f'📊 Всего выбрано: {selected_count} чатов\n\n'
                    f'➕ <b>Добавить еще один чат?</b>\n'
                    f'Отправьте ссылку или username следующего чата\n'
                    f'Или напишите "готово" для завершения',
                    parse_mode='HTML'
                )
            else:
                await bot.send_message(
                    m.chat.id,
                    f'⚠️ <b>Чат уже добавлен</b>\n\n'
                    f'Этот чат уже есть в вашем списке.\n\n'
                    f'➕ Попробуйте добавить другой чат\n'
                    f'Или напишите "готово" для завершения',
                    parse_mode='HTML'
                )
        else:
            # Показываем ошибку и предлагаем попробовать снова
            await bot.send_message(
                m.chat.id,
                f'❌ <b>Не удалось добавить чат</b>\n\n'
                f'💬 Причина: {message}\n\n'
                f'💡 <b>Попробуйте:</b>\n'
                f'• Убедиться что ваш аккаунт состоит в чате\n'
                f'• Проверить правильность ссылки/username\n'
                f'• Попробовать другой формат ввода\n\n'
                f'➕ Попробуйте еще раз или напишите "готово"',
                parse_mode='HTML'
            )
    
    except Exception as e:
        await bot.send_message(
            m.chat.id,
            f'🚨 <b>Критическая ошибка</b>\n\n'
            f'❌ {str(e)[:200]}\n\n'
            f'💡 Попробуйте еще раз или напишите "готово"',
            parse_mode='HTML'
        )

async def check_access_and_respond(m: types.Message):
    """Проверяет доступ пользователя к функциям"""
    db.update_last_activity(m.from_user.id)
    
    if not check_subscription(m.from_user.id):
        await bot.send_message(
            m.chat.id,
            "❌ <b>Доступ ограничен</b>\n\n"
            "Для использования этой функции необходима активная подписка.\n"
            "Приобретите подписку для получения полного доступа.",
            reply_markup=subscription_keyboard()
        )
        return False
    return True

@dp.message_handler(content_types='text', state="*")
async def echo_message(m: types.Message):
    keyboard = types.InlineKeyboardMarkup()
    
    # Обработчики для подписок
    if m.text == '💳 Купить подписку':
        plans = db.get_subscription_plans()
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        
        # Добавляем бесплатный пробный период на 1 день
        keyboard.row(types.InlineKeyboardButton(
            text="🎁 Бесплатный пробный период (1 день)",
            callback_data="free_trial:1"
        ))
        
        for plan_id, name, duration_days, price_usd, description in plans:
            keyboard.row(types.InlineKeyboardButton(
                text=f"{name} - ${price_usd}",
                callback_data=f"buy_plan:{plan_id}"
            ))
        
        await bot.send_message(
            m.chat.id,
            "<b>💳 Доступные подписки:</b>\n\n"
            "🎁 <b>Попробуйте бесплатно!</b> - 1 день полного доступа\n\n"
            "Или выберите подходящий тарифный план:",
            reply_markup=keyboard
        )
        return
        
    elif m.text == '📊 Моя подписка':
        subscription = db.get_user_subscription(m.from_user.id)
        if subscription:
            # Данные подписки: (s.id, s.user_id, s.plan_id, s.start_date, s.end_date, s.is_active, s.crypto_bot_invoice_id, s.payment_status, sp.name, sp.duration_days, sp.price_usd)
            end_date = subscription[4] if subscription[4] else "Навсегда"
            await bot.send_message(
                m.chat.id,
                f"<b>📊 Ваша подписка:</b>\n\n"
                f"📦 План: {subscription[8]}\n"
                f"💰 Стоимость: ${subscription[10]}\n"
                f"📅 Активна до: {end_date}\n"
                f"✅ Статус: Активна"
            )
        else:
            await bot.send_message(
                m.chat.id,
                "<b>📊 Подписка не найдена</b>\n\n"
                "У вас нет активной подписки.\n"
                "Приобретите подписку для доступа к функциям бота.",
                reply_markup=subscription_keyboard()
            )
        return
        
    elif m.text == '💬 Поддержка':
        await bot.send_message(
            m.chat.id,
            "<b>💬 Поддержка</b>\n\n"
            "По всем вопросам обращайтесь:\n"
            "👨‍💻 @qwertytonmil\n\n"
            "Мы поможем вам с настройкой и использованием бота!"
        )
        return
        
    # Админ панель
    elif m.text == '👑 Админ панель' and db.is_admin(m.from_user.id):
        admin_keyboard = types.InlineKeyboardMarkup(row_width=2)
        admin_keyboard.row(
            types.InlineKeyboardButton("👥 Пользователи", callback_data="admin_users"),
            types.InlineKeyboardButton("💎 Подписки", callback_data="admin_subscriptions")
        )
        admin_keyboard.row(
            types.InlineKeyboardButton("🎁 Выдать подписку", callback_data="admin_grant_sub"),
            types.InlineKeyboardButton("❌ Отозвать подписку", callback_data="admin_revoke_sub")
        )
        admin_keyboard.row(
            types.InlineKeyboardButton("📋 Заявки", callback_data="admin_trial_requests")
        )
        
        await bot.send_message(
            m.chat.id,
            "<b>👑 Админ панель</b>\n\n"
            "Управление пользователями и подписками:",
            reply_markup=admin_keyboard
        )
        return
    
    # Проверяем доступ для защищенных команд
    if m.text in ['💬 Доступные чаты', '📤 Запустить спам', '📝 Пост', '🕒 Интервал', '🔄 Аккаунт']:
        if not await check_access_and_respond(m):
            return
    
    if m.text == '💬 Доступные чаты':
        # Получаем выбранные чаты пользователя
        user_chats = db.get_selected_chats_only(m.from_user.id)
        total_chats = len(db.channels())
        
        # Формируем сообщение с текущими чатами
        message_text = f'💬 <b>Управление чатами для рассылки</b>\n\n'
        
        if user_chats:
            message_text += f'📊 <b>Выбрано чатов: {len(user_chats)}</b>\n\n'
            
            for i, chat in enumerate(user_chats, 1):
                channel_id = chat[0]
                additional_text = chat[1] if chat[1] else "Стандартный текст"
                
                # Экранируем HTML символы в дополнительном тексте
                safe_text = additional_text.replace('<', '&lt;').replace('>', '&gt;').replace('&', '&amp;')
                
                message_text += (
                    f'✅ <b>Чат {i}</b>\n'
                    f'   🆔 ID: <code>{channel_id}</code>\n'
                    f'   📝 Текст: {safe_text[:40]}{"..." if len(safe_text) > 40 else ""}\n\n'
                )
        else:
            message_text += f'📭 <b>Нет выбранных чатов</b>\n\n'
        
        # Создаем клавиатуру для управления
        keyboard = types.InlineKeyboardMarkup()
        
        # Главная кнопка добавления чатов
        keyboard.row(
            types.InlineKeyboardButton('➕ Добавить новый чат', callback_data='START_ADD_CHATS')
        )
        
        if total_chats > 0:
            keyboard.row(
                types.InlineKeyboardButton('⚙️ Управление выбором', callback_data='MANAGE_CHAT_SELECTION'),
                types.InlineKeyboardButton('🔄 Обновить список', callback_data='REFRESH_CHATS')
            )
        
        message_text += f'💡 <b>Как добавлять чаты:</b>\n'
        message_text += f'• Нажмите "➕ Добавить новый чат"\n'
        message_text += f'• Отправьте ссылку вида: https://t.me/channel_name\n'
        message_text += f'• Или username вида: @channel_name\n'
        message_text += f'• Или просто: channel_name\n\n'
        message_text += f'🎯 <b>Важно:</b> Ваш аккаунт должен состоять в чате!'
        
        await bot.send_message(m.chat.id, message_text, reply_markup=keyboard, parse_mode='HTML')
        
    elif m.text == '📤 Запустить спам':
        # Проверяем, подключен ли клиент пользователя
        user_client = await user_client_manager.get_client_for_user(m.from_user.id)
        
        if not user_client:
            await bot.send_message(
                m.chat.id,
                '❌ <b>Ошибка запуска спама!</b>\n\n'
                '🔐 У вас нет подключенного Telegram аккаунта\n\n'
                '📱 <b>Как исправить:</b>\n'
                '1️⃣ Перейдите во вкладку "🔄 Аккаунт"\n'
                '2️⃣ Подключите свой номер телефона\n'
                '3️⃣ Пройдите авторизацию\n'
                '4️⃣ Попробуйте запустить спам снова\n\n'
                '💡 Без подключенного аккаунта рассылка невозможна!',
                parse_mode='HTML'
            )
            return
        
        # Проверяем наличие чатов
        channels = db.channels()
        if not channels:
            await bot.send_message(
                m.chat.id,
                '❌ <b>Нет чатов для рассылки!</b>\n\n'
                '📭 Список чатов пуст\n\n'
                '➕ <b>Добавьте чаты:</b>\n'
                '• Через админ панель\n'
                '• Или в разделе "💬 Доступные чаты"',
                parse_mode='HTML'
            )
            return
        
        # Активируем персональный спам-режим для пользователя
        db.toggle_user_spam_mode(m.from_user.id, 1)
        
        # Создаем клавиатуру только с кнопкой остановки спама
        stop_spam_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        stop_spam_keyboard.row(types.KeyboardButton('🛑 Прекратить спам'))
        
        # Получаем настройки пользователя для отображения информации
        user_settings = db.get_user_settings(m.from_user.id)
        post_text, post_photo, post_video, delay_minutes, spam_mode_enabled = user_settings
        
        await bot.send_message(
            m.chat.id, 
            f'🚀 <b>Спам-режим запущен!</b>\n\n'
            f'📊 <b>Статистика:</b>\n'
            f'💬 Чатов для рассылки: {len(channels)}\n'
            f'⏱ Интервал: {delay_minutes} минут\n'
            f'📝 Пост готов к отправке\n\n'
            f'🔄 <b>Автоматическая рассылка активна</b>\n'
            f'Сообщения отправляются с указанным интервалом\n\n'
            f'Для остановки нажмите кнопку ниже ⬇️', 
            reply_markup=stop_spam_keyboard,
            parse_mode='HTML'
        )
        
        # Запускаем персональную рассылку с подробным логированием
        asyncio.create_task(start_personal_spam(m.from_user.id))
    elif m.text in ['🛑 Остановить спам', '🛑 Прекратить спам']:
        # Деактивируем персональный спам-режим для пользователя
        db.toggle_user_spam_mode(m.from_user.id, 0)
        db.setSpam(0)  # Глобальное отключение спама для совместимости
        
        # Возвращаем обычную клавиатуру
        if db.is_admin(m.from_user.id):
            # Админская клавиатура
            admin_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
            admin_keyboard.row(types.KeyboardButton('📤 Запустить спам'), types.KeyboardButton('📝 Пост'))
            admin_keyboard.row(types.KeyboardButton('💬 Доступные чаты'), types.KeyboardButton('🕒 Интервал'))
            admin_keyboard.row(types.KeyboardButton('💡 Информация'), types.KeyboardButton('🔄 Аккаунт'))
            admin_keyboard.row(types.KeyboardButton('👑 Админ панель'))
            keyboard = admin_keyboard
        else:
            keyboard = welcome_keyboard()
        
        await bot.send_message(
            m.chat.id, 
            '⏹ <b>Спам-режим остановлен!</b>\n\n'
            '✅ Рассылка завершена\n'
            '🔄 Возвращаемся к обычному режиму\n'
            '📱 Все функции бота снова доступны', 
            reply_markup=keyboard,
            parse_mode='HTML'
        )
    elif m.text == '🕒 Интервал':
        # Получаем персональные настройки пользователя
        user_settings = db.get_user_settings(m.from_user.id)
        post_text, post_photo, post_video, delay_minutes, spam_mode_enabled = user_settings
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.row(types.InlineKeyboardButton(text='🕘 Изменить интервал', callback_data='USER_EDIT_DELAY'))
        
        await bot.send_message(
            m.chat.id, 
            f'🔃 <b>Ваш персональный интервал:</b> {delay_minutes} минут(а)\n\n'
            f'⚙️ Этот интервал используется только для вашего аккаунта\n'
            f'🕒 Задержка между отправкой сообщений в чаты', 
            reply_markup=keyboard,
            parse_mode='HTML'
        )

    elif m.text == '📝 Пост':
        # Получаем персональные настройки пользователя
        user_settings = db.get_user_settings(m.from_user.id)
        post_text, post_photo, post_video, delay_minutes, spam_mode_enabled = user_settings
        
        # Показываем пост пользователя с медиа (если есть)
        try:
            import os
            
            if post_photo:
                # Проверяем, это локальный файл или file_id
                if post_photo.startswith('media/') and os.path.exists(post_photo):
                    # Локальный файл - отправляем как InputFile
                    print(f"📸 Отправляем локальное фото: {post_photo}")
                    with open(post_photo, 'rb') as photo_file:
                        await bot.send_photo(m.chat.id, photo_file, caption=post_text)
                else:
                    # file_id - отправляем как есть
                    print(f"📸 Отправляем фото по file_id: {post_photo}")
                    await bot.send_photo(m.chat.id, post_photo, caption=post_text)
                    
            elif post_video:
                # Проверяем, это локальный файл или file_id
                if post_video.startswith('media/') and os.path.exists(post_video):
                    # Локальный файл - отправляем как InputFile
                    print(f"🎥 Отправляем локальное видео: {post_video}")
                    with open(post_video, 'rb') as video_file:
                        await bot.send_video(m.chat.id, video_file, caption=post_text)
                else:
                    # file_id - отправляем как есть
                    print(f"🎥 Отправляем видео по file_id: {post_video}")
                    await bot.send_video(m.chat.id, post_video, caption=post_text)
            else:
                await bot.send_message(m.chat.id, post_text)
                
        except Exception as e:
            # Если медиа недоступно, показываем только текст
            print(f"❌ Ошибка отправки медиа в посте: {e}")
            await bot.send_message(m.chat.id, post_text)

        # Создаем клавиатуру только для редактирования поста
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        # Основные кнопки редактирования поста
        keyboard.row(
            types.InlineKeyboardButton(text='📜 Изменить текст', callback_data='USER_EDIT_TEXT'),
            types.InlineKeyboardButton(text='🏙 Изменить фото', callback_data='USER_UPLOAD_PHOTO')
        )
        keyboard.row(
            types.InlineKeyboardButton(text='🎥 Изменить видео', callback_data='USER_UPLOAD_VIDEO'),
            types.InlineKeyboardButton(text='❌ Удалить медиа', callback_data='USER_DELETE_MEDIA')
        )
        
        # Простое информационное сообщение о статусе
        status_text = "🚀 Спам активен" if spam_mode_enabled else "💤 Спам выключен"
        
        await bot.send_message(
            m.chat.id, 
            f'<b>🔝 Ваш персональный пост 🔝</b>\n\n'
            f'📊 <b>Статус:</b> {status_text}\n\n'
            f'• Для поста с шрифтами используйте @format_robot', 
            reply_markup=keyboard,
            parse_mode='HTML'
        )

    elif m.text == '🔄 Аккаунт':
        # Получаем все аккаунты пользователя
        user_accounts = db.get_user_accounts(m.from_user.id)
        selected_account = db.get_selected_account(m.from_user.id)
        
        keyboard = types.InlineKeyboardMarkup()
        
        if user_accounts:
            message_text = "<b>📱 Ваши Telegram аккаунты:</b>\n\n"
            
            for i, account in enumerate(user_accounts, 1):
                account_id, phone, name, is_active, is_selected, created = account
                status_icon = "✅" if is_active else "❌"
                selected_icon = "🌟" if is_selected else "⚪"
                
                message_text += f"{selected_icon} <b>Аккаунт {i}:</b>\n"
                message_text += f"   📞 {phone}\n"
                message_text += f"   📛 {name}\n"
                message_text += f"   {status_icon} {'Активен' if is_active else 'Отключен'}\n\n"
                
                # Кнопки управления аккаунтом
                if is_active and not is_selected:
                    keyboard.row(types.InlineKeyboardButton(f"🌟 Выбрать {name}", callback_data=f"SELECT_ACCOUNT:{account_id}"))
                elif is_active and is_selected:
                    keyboard.row(types.InlineKeyboardButton(f"✅ Используется: {name}", callback_data="noop"))
                    
                keyboard.row(types.InlineKeyboardButton(f"🗑 Удалить {name}", callback_data=f"DELETE_ACCOUNT:{account_id}"))
            
            message_text += f"<i>🌟 - выбранный для рассылки</i>"
        else:
            message_text = "<b>📱 Telegram аккаунты:</b>\n\n❌ У вас нет подключенных аккаунтов\n\n<i>Подключите аккаунт для работы спам-функций</i>"
        
        # Кнопка для добавления нового аккаунта
        keyboard.row(types.InlineKeyboardButton(text='➕ Подключить новый аккаунт', callback_data='CONNECT_NEW_PHONE'))
        
        await bot.send_message(m.chat.id, message_text, reply_markup=keyboard, parse_mode='HTML')

@dp.callback_query_handler(lambda c: c.data, state="*")
async def poc_callback_but(c: types.CallbackQuery, state: FSMContext):
    await c.answer()  # Убираем вечную загрузку кнопок
    m = c.message
    keyboard = types.InlineKeyboardMarkup()
    
    # Логирование для отладки
    print(f"🔧 DEBUG: Получен callback: {c.data} от пользователя {c.from_user.id}")
    
    if 'EDIT_ID:' in c.data:
        channel_id = c.data.split(':')[1]
        try:
            addit_text = db.get_additional_text(channel_id)[0]
        except:
            addit_text = None
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(*[types.InlineKeyboardButton(text=name, callback_data=cb) for name, cb in
                       {'❌ Покинуть чат': f'LFC:{channel_id}', '🛑 Остановить спам': f'STOP_SPAM:{channel_id}', '🔄 Изменить задержку': f'CHANGE_TIMEOUT:{channel_id}'}.items()])
        if addit_text != None:
            keyboard.add(*[types.InlineKeyboardButton(text=name, callback_data=cb) for name, cb in
                           {'🗃 Изменить дополнительный текст': f'ADD_ADDITIONAL:{channel_id}'}.items()])
            await bot.send_message(m.chat.id, f'🗃 Текущий дополнительный текст для данного чата: {addit_text}', reply_markup=keyboard)
        else:
            keyboard.add(*[types.InlineKeyboardButton(text=name, callback_data=cb) for name, cb in
                           {'🗃 Добавить дополнительный текст': f'ADD_ADDITIONAL:{channel_id}'}.items()])
            await bot.send_message(m.chat.id, f'🗃 Дополнительного текста для данного чата не найдено.', reply_markup=keyboard)
    elif 'ADD_ADDITIONAL:' in c.data:
        channel_id = c.data.split(':')[1]
        async with state.proxy() as data:
            data['channel_id'] = channel_id
        await bot.send_message(m.chat.id, f'💬 Введите дополнительный текст для данного чата:', reply_markup=keyboard)
        await addition.first()
    elif 'LFC:' in c.data:
        log = await user.leave_from_channel(c.data.split(':')[1])
        if log:
            text = f'☑️ Вы успешно покинули данный чат.'
        else:
            text = '❌ Возникли некие трудности при выходе.'
        await bot.send_message(m.chat.id, text)
    elif 'STOP_SPAM:' in c.data:
        channel_id = c.data.split(':')[1]
        db.stop_spam_for_channel(channel_id)
        await bot.send_message(m.chat.id, f'🛑 Спам в данном чате был остановлен.')
    elif 'CHANGE_TIMEOUT:' in c.data:
        channel_id = c.data.split(':')[1]
        async with state.proxy() as data:
            data['channel_id'] = channel_id
        await bot.send_message(m.chat.id, '🕒 Отправь мне интервал рассылки для этого чата (в минутах):')
        await channel_time.next()
    elif 'EDIT_TEXT' == c.data:
        await bot.send_message(m.chat.id, '📄 Введите текст поста:')
        await post.first()
    elif 'EDIT_PHOTO' == c.data:
        await bot.send_message(m.chat.id, '🏙 Отправь мне новое фото для изменения:')
    elif 'DEL_PHOTO' == c.data:
        db.change_photo('')
        await bot.send_message(m.chat.id, '❌ Фото было успешно удалено.')
    elif 'RESET_SESSION' == c.data:
        try:
            from user import reset_session
            reset_session()
            await bot.send_message(m.chat.id, '🗑 <b>Сессия сброшена!</b>\n\n'
                                             'Теперь можете изменить API_ID и API_HASH в переменных окружения и переподключиться.', 
                                  parse_mode='HTML')
        except Exception as e:
            await bot.send_message(m.chat.id, f'❌ Ошибка при сбросе сессии: {e}')
    
    # Новые обработчики для выбора чатов
    elif 'TOGGLE_CHAT:' in c.data:
        channel_id = c.data.split(':')[1]
        success = db.toggle_chat_selection(c.from_user.id, channel_id)
        
        if success:
            # Обновляем интерфейс
            user_chats = db.get_user_selected_chats(c.from_user.id)
            selected_count = sum(1 for chat in user_chats if chat[-1] == 1)
            
            # Находим информацию о переключенном чате
            toggled_chat = next((chat for chat in user_chats if chat[0] == channel_id), None)
            is_selected = toggled_chat[-1] == 1 if toggled_chat and toggled_chat[-1] is not None else False
            
            action = "выбран" if is_selected else "исключен"
            icon = "✅" if is_selected else "⭕"
            
            await bot.send_message(
                m.chat.id,
                f'{icon} <b>Чат {action} для рассылки</b>\n\n'
                f'📊 Выбрано чатов: {selected_count}/{len(user_chats)}\n\n'
                f'💡 Вернитесь в "💬 Доступные чаты" чтобы увидеть обновленный список',
                parse_mode='HTML'
            )
        else:
            await bot.send_message(m.chat.id, '❌ Ошибка при изменении выбора чата')
    
    elif c.data == 'SELECT_ALL_CHATS':
        # Выбираем все чаты
        all_channels = db.channels()
        success_count = 0
        
        for channel in all_channels:
            if db.set_chat_selection(c.from_user.id, channel[0], True):
                success_count += 1
        
        await bot.send_message(
            m.chat.id,
            f'✅ <b>Все чаты выбраны для рассылки</b>\n\n'
            f'📊 Выбрано: {success_count} чатов\n\n'
            f'💡 Вернитесь в "💬 Доступные чаты" чтобы увидеть обновленный список',
            parse_mode='HTML'
        )
    
    elif c.data == 'DESELECT_ALL_CHATS':
        # Отменяем выбор всех чатов
        all_channels = db.channels()
        success_count = 0
        
        for channel in all_channels:
            if db.set_chat_selection(c.from_user.id, channel[0], False):
                success_count += 1
        
        await bot.send_message(
            m.chat.id,
            f'⭕ <b>Все чаты исключены из рассылки</b>\n\n'
            f'📊 Исключено: {success_count} чатов\n\n'
            f'💡 Вернитесь в "💬 Доступные чаты" чтобы увидеть обновленный список',
            parse_mode='HTML'
        )
    
    elif c.data == 'REFRESH_CHATS':
        # Перенаправляем на обновление списка чатов
        await bot.send_message(
            m.chat.id,
            f'🔄 <b>Обновление списка чатов</b>\n\n'
            f'💡 Нажмите "💬 Доступные чаты" для просмотра актуального списка',
            parse_mode='HTML'
        )
    
    elif c.data == 'START_ADD_CHATS':
        # Начинаем процесс добавления чатов
        await bot.send_message(
            m.chat.id,
            f'➕ <b>Добавление новых чатов</b>\n\n'
            f'📝 Отправьте ссылку или username чата:\n\n'
            f'<b>Примеры:</b>\n'
            f'• https://t.me/channel_name\n'
            f'• @channel_name\n' 
            f'• channel_name\n\n'
            f'🎯 <b>Важно:</b> Ваш аккаунт должен состоять в чате!\n\n'
            f'💡 После добавления одного чата вы можете сразу отправить следующий\n'
            f'🛑 Напишите "стоп" или "готово" чтобы завершить добавление',
            parse_mode='HTML'
        )
        
        # Переводим в состояние ожидания ввода чата
        await AddChats.waiting_chat_input.set()
    
    elif c.data == 'MANAGE_CHAT_SELECTION':
        # Показываем интерфейс управления выбором чатов (старая система)
        user_chats = db.get_user_selected_chats(c.from_user.id)
        
        if not user_chats:
            await bot.send_message(
                m.chat.id,
                f'📭 <b>Список чатов пуст</b>\n\n'
                f'💡 Сначала добавьте чаты через кнопку "➕ Добавить новый чат"',
                parse_mode='HTML'
            )
            return
        
        # Подсчитываем выбранные чаты
        selected_count = sum(1 for chat in user_chats if chat[-1] == 1)
        
        # Формируем сообщение с чатами и возможностью выбора
        message_text = f'⚙️ <b>Управление выбором чатов:</b>\n\n'
        message_text += f'📊 <b>Выбрано: {selected_count}/{len(user_chats)} чатов</b>\n\n'
        
        # Создаем клавиатуру с кнопками выбора
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        
        for i, chat in enumerate(user_chats, 1):
            channel_id = chat[0]
            additional_text = chat[1] if chat[1] else "Стандартный текст"
            is_selected = chat[-1] == 1 if chat[-1] is not None else True
            
            # Иконки состояния
            select_icon = "✅" if is_selected else "⭕"
            
            # Краткая информация о чате
            chat_info = f"{select_icon} Чат {i} | {additional_text[:25]}{'...' if len(additional_text) > 25 else ''}"
            
            # Кнопка переключения выбора
            callback_data = f"TOGGLE_CHAT:{channel_id}"
            keyboard.add(types.InlineKeyboardButton(chat_info, callback_data=callback_data))
        
        # Кнопки управления
        keyboard.row(
            types.InlineKeyboardButton('✅ Выбрать все', callback_data='SELECT_ALL_CHATS'),
            types.InlineKeyboardButton('❌ Отменить все', callback_data='DESELECT_ALL_CHATS')
        )
        keyboard.row(
            types.InlineKeyboardButton('🔙 Назад к чатам', callback_data='BACK_TO_CHATS')
        )
        
        message_text += f'💡 <b>Управление:</b>\n'
        message_text += f'• Нажмите на чат чтобы включить/выключить\n'
        message_text += f'• ✅ = чат выбран для рассылки\n'
        message_text += f'• ⭕ = чат исключен из рассылки'
        
        await bot.send_message(m.chat.id, message_text, reply_markup=keyboard, parse_mode='HTML')
    
    elif c.data == 'BACK_TO_CHATS':
        # Возвращаемся к основному интерфейсу чатов
        await bot.send_message(
            m.chat.id,
            f'🔙 <b>Возвращение к управлению чатами</b>\n\n'
            f'💡 Нажмите "💬 Доступные чаты" для просмотра списка',
            parse_mode='HTML'
        )
    elif 'RECONNECT_ACCOUNT' == c.data:
        try:
            from user import reconnect_client
            await bot.send_message(m.chat.id, '⏳ Попытка переподключения...')
            success = await reconnect_client()
            if success:
                from user import client
                me = await client.get_me()
                await bot.send_message(m.chat.id, f'✅ <b>Успешно подключен!</b>\n\n'
                                                 f'Аккаунт: @{me.username or "нет_username"} ({me.first_name})', 
                                      parse_mode='HTML')
            else:
                await bot.send_message(m.chat.id, '❌ <b>Не удалось подключиться</b>\n\n'
                                                 'Возможные причины:\n'
                                                 '• Неверные API_ID или API_HASH\n'
                                                 '• Аккаунт заблокирован/удален\n'
                                                 '• Проблемы с интернетом\n\n'
                                                 'Попробуйте сбросить сессию и установить новые данные.', 
                                      parse_mode='HTML')
        except Exception as e:
            await bot.send_message(m.chat.id, f'❌ Ошибка переподключения: {e}')
    
    # Обработчики персональных настроек пользователя
    elif 'USER_EDIT_TEXT' == c.data:
        await bot.send_message(m.chat.id, '📄 Введите новый текст для вашего поста:')
        await UserSettings.edit_text.set()
    
    elif 'USER_EDIT_MEDIA' == c.data:
        keyboard = types.InlineKeyboardMarkup()
        keyboard.row(
            types.InlineKeyboardButton("🖼 Загрузить фото", callback_data="USER_UPLOAD_PHOTO"),
            types.InlineKeyboardButton("🎥 Загрузить видео", callback_data="USER_UPLOAD_VIDEO")
        )
        keyboard.row(types.InlineKeyboardButton("❌ Удалить медиа", callback_data="USER_DELETE_MEDIA"))
        
        await bot.send_message(
            m.chat.id,
            '🖼 <b>Управление медиа файлами:</b>\n\n'
            'Выберите действие с медиа контентом для вашего поста:',
            reply_markup=keyboard,
            parse_mode='HTML'
        )
    
    elif 'USER_UPLOAD_PHOTO' == c.data:
        await bot.send_message(m.chat.id, '🖼 Отправьте фото для вашего поста:')
        await UserSettings.edit_media.set()
        async with state.proxy() as data:
            data['media_type'] = 'photo'
    
    elif 'USER_UPLOAD_VIDEO' == c.data:
        await bot.send_message(m.chat.id, '🎥 Отправьте видео для вашего поста:')
        await UserSettings.edit_media.set()
        async with state.proxy() as data:
            data['media_type'] = 'video'
    
    elif 'USER_DELETE_MEDIA' == c.data:
        try:
            print(f"🗑️ УДАЛЕНИЕ МЕДИА: Пользователь {c.from_user.id}")
            
            # Удаляем локальные файлы если они существуют
            import os
            user_photo_path = f"media/user_{c.from_user.id}_photo.jpg"
            user_video_path = f"media/user_{c.from_user.id}_video.mp4"
            
            if os.path.exists(user_photo_path):
                os.remove(user_photo_path)
                print(f"📸 Удален локальный файл фото: {user_photo_path}")
                
            if os.path.exists(user_video_path):
                os.remove(user_video_path)
                print(f"🎥 Удален локальный файл видео: {user_video_path}")
            
            # Очищаем базу данных
            db.update_user_post_media(c.from_user.id, '', '')
            print(f"✅ Медиа очищено в базе данных для пользователя {c.from_user.id}")
            
            await bot.send_message(c.message.chat.id, '✅ Медиа файлы полностью удалены из вашего поста!')
        
        except Exception as e:
            print(f"❌ Ошибка удаления медиа: {e}")
            await bot.send_message(c.message.chat.id, f'❌ Ошибка удаления медиа: {e}')
    
    elif 'USER_EDIT_DELAY' == c.data:
        await bot.send_message(
            m.chat.id,
            '🕒 <b>Настройка задержки рассылки</b>\n\n'
            'Введите задержку между сообщениями в минутах:\n'
            '<i>Например: 5 (для 5 минут задержки)</i>\n\n'
            '⚠️ Только целые числа, кратные минуте!',
            parse_mode='HTML'
        )
        await UserSettings.edit_delay.set()
    
    elif 'USER_START_SPAM' == c.data:
        db.toggle_user_spam_mode(m.from_user.id, 1)
        await bot.send_message(
            m.chat.id,
            '🚀 <b>Спам-режим запущен!</b>\n\n'
            'Теперь бот будет автоматически рассылать ваш пост в выбранные чаты.',
            parse_mode='HTML'
        )
    
    elif 'USER_STOP_SPAM' == c.data:
        db.toggle_user_spam_mode(m.from_user.id, 0)
        await bot.send_message(
            m.chat.id,
            '🛑 <b>Спам-режим остановлен!</b>\n\n'
            'Автоматическая рассылка прекращена.',
            parse_mode='HTML'
        )
    
    elif 'CONNECT_NEW_PHONE' == c.data:
        if not check_subscription(m.from_user.id):
            await bot.send_message(
                m.chat.id, 
                "❌ Эта функция доступна только подписчикам",
                reply_markup=subscription_keyboard()
            )
            return
            
        await bot.send_message(
            m.chat.id,
            '📱 <b>Подключение номера телефона</b>\n\n'
            'Для работы автопостинга нужно подключить ваш номер телефона.\n'
            'Введите номер в формате +1234567890 или 81234567890:'
        )
        await phone_auth.phone_number.set()
    
    # Управление индивидуальными аккаунтами
    elif 'SELECT_ACCOUNT:' in c.data:
        try:
            print(f"🔧 DEBUG: Обрабатывается SELECT_ACCOUNT для пользователя {c.from_user.id}")
            if not check_subscription(m.from_user.id):
                print(f"🔧 DEBUG: У пользователя {c.from_user.id} нет подписки")
                await bot.send_message(
                    m.chat.id, 
                    "❌ Эта функция доступна только подписчикам",
                    reply_markup=subscription_keyboard()
                )
                return
                
            account_id = int(c.data.split(':')[1])
            print(f"🔧 DEBUG: Выбирается аккаунт {account_id} для пользователя {c.from_user.id}")
            
            # Проверяем метод select_account
            try:
                db.select_account(m.from_user.id, account_id)
                print(f"🔧 DEBUG: Метод select_account выполнен успешно")
            except Exception as e:
                print(f"❌ ERROR в select_account: {e}")
                await bot.send_message(m.chat.id, f"❌ Ошибка выбора аккаунта: {e}")
                return
            
            # Получаем информацию об аккаунте
            try:
                accounts = db.get_user_accounts(m.from_user.id)
                print(f"🔧 DEBUG: Получено аккаунтов: {len(accounts) if accounts else 0}")
            except Exception as e:
                print(f"❌ ERROR в get_user_accounts: {e}")
                await bot.send_message(m.chat.id, f"❌ Ошибка получения аккаунтов: {e}")
                return
                
            selected_account = None
            for account in accounts:
                if account[0] == account_id:
                    selected_account = account
                    break
            
            print(f"🔧 DEBUG: Найден выбранный аккаунт: {selected_account is not None}")
            
            if selected_account:
                await bot.send_message(
                    m.chat.id,
                    f"✅ <b>Аккаунт выбран для рассылки!</b>\n\n"
                    f"📞 {selected_account[1]}\n"
                    f"📛 {selected_account[2]}\n\n"
                    f"Теперь все рассылки будут отправляться с этого аккаунта.",
                    parse_mode='HTML'
                )
                print(f"🔧 DEBUG: Сообщение об успешном выборе отправлено")
            else:
                await bot.send_message(m.chat.id, "❌ Аккаунт не найден")
                print(f"🔧 DEBUG: Аккаунт с ID {account_id} не найден")
        except Exception as e:
            print(f"❌ ERROR в SELECT_ACCOUNT: {e}")
            await bot.send_message(m.chat.id, f"❌ Ошибка: {e}")
    
    elif 'DELETE_ACCOUNT:' in c.data:
        try:
            print(f"🔧 DEBUG: Обрабатывается DELETE_ACCOUNT для пользователя {c.from_user.id}")
            account_id = int(c.data.split(':')[1])
            print(f"🔧 DEBUG: ID аккаунта для удаления: {account_id}")
            
            # Получаем информацию об аккаунте
            try:
                accounts = db.get_user_accounts(m.from_user.id)
                print(f"🔧 DEBUG: Получено аккаунтов для удаления: {len(accounts) if accounts else 0}")
            except Exception as e:
                print(f"❌ ERROR в get_user_accounts: {e}")
                await bot.send_message(m.chat.id, f"❌ Ошибка получения аккаунтов: {e}")
                return
                
            account_to_delete = None
            for account in accounts:
                if account[0] == account_id:
                    account_to_delete = account
                    break
            
            print(f"🔧 DEBUG: Найден аккаунт для удаления: {account_to_delete is not None}")
            
            if account_to_delete:
                keyboard = types.InlineKeyboardMarkup()
                keyboard.row(
                    types.InlineKeyboardButton("✅ Подтвердить", callback_data=f"CONFIRM_DELETE:{account_id}"),
                    types.InlineKeyboardButton("❌ Отменить", callback_data="noop")
                )
                
                await bot.send_message(
                    m.chat.id,
                    f"❓ <b>Подтвердите удаление аккаунта:</b>\n\n"
                    f"📞 {account_to_delete[1]}\n"
                    f"📛 {account_to_delete[2]}\n\n"
                    f"⚠️ Это действие нельзя отменить!",
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
                print(f"🔧 DEBUG: Сообщение подтверждения удаления отправлено")
            else:
                await bot.send_message(m.chat.id, "❌ Аккаунт не найден")
                print(f"🔧 DEBUG: Аккаунт с ID {account_id} для удаления не найден")
        except Exception as e:
            print(f"❌ ERROR в DELETE_ACCOUNT: {e}")
            await bot.send_message(m.chat.id, f"❌ Ошибка: {e}")
    
    elif 'CONFIRM_DELETE:' in c.data:
        try:
            print(f"🔧 DEBUG: Обрабатывается CONFIRM_DELETE для пользователя {c.from_user.id}")
            account_id = int(c.data.split(':')[1])
            print(f"🔧 DEBUG: Подтверждение удаления аккаунта {account_id}")
            
            try:
                db.delete_user_account(m.from_user.id, account_id)
                print(f"🔧 DEBUG: Аккаунт {account_id} успешно удален из базы")
            except Exception as e:
                print(f"❌ ERROR в delete_user_account: {e}")
                await bot.send_message(m.chat.id, f"❌ Ошибка удаления аккаунта: {e}")
                return
            
            await bot.send_message(
                m.chat.id,
                "✅ <b>Аккаунт удален!</b>\n\n"
                "Аккаунт успешно удален из вашего списка.",
                parse_mode='HTML'
            )
            print(f"🔧 DEBUG: Сообщение об успешном удалении отправлено")
        except Exception as e:
            print(f"❌ ERROR в CONFIRM_DELETE: {e}")
            await bot.send_message(m.chat.id, f"❌ Ошибка: {e}")
    
    # Бесплатный пробный период - подача заявки
    elif 'free_trial:' in c.data:
        # Проверяем есть ли у пользователя уже активная подписка
        existing_subscription = db.get_user_subscription(c.from_user.id)
        if existing_subscription:
            await bot.send_message(
                m.chat.id,
                "❌ <b>У вас уже есть активная подписка</b>\n\n"
                "Пробный период доступен только для новых пользователей.",
                parse_mode='HTML'
            )
            return
        
        # Проверяем не подавал ли пользователь уже заявку или не использовал ли пробный период
        trial_request_exists = db.c.execute(
            'SELECT id FROM TRIAL_REQUESTS WHERE user_id = ?',
            (c.from_user.id,)
        ).fetchone()
        
        # Проверяем использовал ли пользователь именно ПРОБНЫЙ период (не любую подписку)
        trial_plan_id = db.c.execute(
            "SELECT id FROM SUBSCRIPTION_PLANS WHERE name = 'Пробный период'"
        ).fetchone()
        
        trial_used = None
        if trial_plan_id:
            trial_used = db.c.execute(
                'SELECT id FROM SUBSCRIPTIONS WHERE user_id = ? AND plan_id = ?',
                (c.from_user.id, trial_plan_id[0])
            ).fetchone()
        
        if trial_request_exists:
            # Проверяем статус заявки
            request_status = db.c.execute(
                'SELECT status FROM TRIAL_REQUESTS WHERE user_id = ?',
                (c.from_user.id,)
            ).fetchone()[0]
            
            if request_status == 'pending':
                await bot.send_message(
                    m.chat.id,
                    "⏳ <b>Заявка уже подана</b>\n\n"
                    "Ваша заявка на пробный период ожидает рассмотрения администратором.\n"
                    "Как только заявка будет одобрена, вы получите уведомление.",
                    parse_mode='HTML'
                )
            elif request_status == 'rejected':
                await bot.send_message(
                    m.chat.id,
                    "❌ <b>Заявка отклонена</b>\n\n"
                    "Ваша заявка на пробный период была отклонена администратором.\n"
                    "Для получения дополнительной информации обратитесь в поддержку.",
                    parse_mode='HTML'
                )
            elif request_status == 'approved':
                await bot.send_message(
                    m.chat.id,
                    "✅ <b>Пробный период уже предоставлен</b>\n\n"
                    "Ваша заявка была одобрена и пробный период активирован.",
                    parse_mode='HTML'
                )
            return
        
        if trial_used:
            await bot.send_message(
                m.chat.id,
                "❌ <b>Пробный период уже использован</b>\n\n"
                "Каждый пользователь может использовать бесплатный пробный период только один раз.",
                parse_mode='HTML'
            )
            return
        
        # Создаем заявку на пробный период
        username = c.from_user.username if c.from_user.username else "без username"
        request_id = db.create_trial_request(c.from_user.id, username)
        
        if request_id:
            await bot.send_message(
                m.chat.id,
                "📋 <b>Заявка подана!</b>\n\n"
                "✅ Ваша заявка на бесплатный пробный период отправлена администратору\n"
                "⏳ Ожидайте рассмотрения (обычно до 24 часов)\n"
                "📬 Вы получите уведомление о решении\n\n"
                "💡 В заявке указаны ваши данные:\n"
                f"🆔 ID: {c.from_user.id}\n"
                f"👤 Username: @{username}",
                parse_mode='HTML'
            )
        else:
            await bot.send_message(
                m.chat.id,
                "❌ Ошибка создания заявки. Попробуйте позже.",
                parse_mode='HTML'
            )
    
    # Покупка подписок
    elif 'buy_plan:' in c.data:
        plan_id = int(c.data.split(':')[1])
        plans = db.get_subscription_plans()
        selected_plan = None
        
        for plan in plans:
            if plan[0] == plan_id:
                selected_plan = plan
                break
        
        if selected_plan:
            # Создаем инвойс в CryptoBot
            plan_name, duration_days, price_usd, description = selected_plan[1], selected_plan[2], selected_plan[3], selected_plan[4]
            
            invoice_data = await crypto_api.create_invoice(
                amount=price_usd,
                description=f"Подписка {plan_name}",
                payload=f"subscription:{m.from_user.id}:{plan_id}"
            )
            
            if invoice_data:
                # Создаем запись о подписке в БД
                subscription_id = db.create_subscription(
                    user_id=m.from_user.id,
                    plan_id=plan_id,
                    crypto_bot_invoice_id=invoice_data['invoice_id']
                )
                
                keyboard = types.InlineKeyboardMarkup()
                keyboard.add(types.InlineKeyboardButton(
                    "💳 Перейти к оплате",
                    url=invoice_data['pay_url']
                ))
                keyboard.add(types.InlineKeyboardButton(
                    "🔄 Проверить оплату",
                    callback_data=f"check_payment:{invoice_data['invoice_id']}"
                ))
                
                await bot.send_message(
                    m.chat.id,
                    f"<b>💳 Счет создан!</b>\n\n"
                    f"📦 План: {plan_name}\n"
                    f"💰 Сумма: ${price_usd}\n"
                    f"📝 Описание: {description}\n\n"
                    f"👇 Нажмите кнопку для оплаты:",
                    reply_markup=keyboard
                )
            else:
                await bot.send_message(m.chat.id, "❌ Ошибка создания счета. Попробуйте позже.")
    
    # Проверка оплаты
    elif 'check_payment:' in c.data:
        invoice_id = c.data.split(':')[1]
        
        # Проверяем статус оплаты
        is_paid = await crypto_api.check_payment(invoice_id)
        
        if is_paid:
            # Находим подписку по invoice_id и активируем её
            subscription = db.c.execute(
                'SELECT id, user_id, plan_id FROM SUBSCRIPTIONS WHERE crypto_bot_invoice_id = ?',
                (invoice_id,)
            ).fetchone()
            
            if subscription:
                db.activate_subscription(subscription[0])
                
                plan = db.c.execute(
                    'SELECT name FROM SUBSCRIPTION_PLANS WHERE id = ?',
                    (subscription[2],)
                ).fetchone()
                
                await bot.send_message(
                    m.chat.id,
                    f"✅ <b>Оплата успешна!</b>\n\n"
                    f"🎉 Подписка '{plan[0]}' активирована!\n"
                    f"Теперь у вас есть полный доступ ко всем функциям бота.\n\n"
                    f"Используйте /start для перехода в главное меню.",
                    reply_markup=welcome_keyboard()
                )
            else:
                await bot.send_message(m.chat.id, "❌ Подписка не найдена")
        else:
            await bot.send_message(m.chat.id, "⏳ Оплата еще не поступила. Попробуйте позже.")
    
    # Главное меню
    elif c.data == 'back_to_main':
        await bot.send_message(
            m.chat.id,
            "<b>🚀 Главное меню</b>\n\n"
            "Выберите нужную функцию:",
            reply_markup=welcome_keyboard(),
            parse_mode='HTML'
        )
    
    # Админ панель
    elif 'admin_users' == c.data and db.is_admin(m.from_user.id):
        users = db.get_all_users()
        
        text = "<b>👥 Все пользователи:</b>\n\n"
        for user in users[:20]:  # Показываем первых 20
            user_id, username, first_name, last_name, is_admin, reg_date, last_activity = user
            name = f"{first_name or ''} {last_name or ''}".strip() or "Нет имени"
            username_str = f"@{username}" if username else "Нет username"
            status = "👑 Админ" if is_admin else ("✅ Подписчик" if db.has_active_subscription(user_id) else "❌ Без подписки")
            
            text += f"ID: {user_id}\n{name} ({username_str})\n{status}\n\n"
        
        if len(users) > 20:
            text += f"... и еще {len(users) - 20} пользователей"
        
        text += f"\n📊 Всего пользователей: {len(users)}"
        
        await bot.send_message(m.chat.id, text)
    
    elif 'admin_subscriptions' == c.data and db.is_admin(m.from_user.id):
        # Статистика по подпискам
        active_subs = db.c.execute('''
            SELECT COUNT(*) FROM SUBSCRIPTIONS 
            WHERE is_active = 1 AND (end_date IS NULL OR end_date > CURRENT_TIMESTAMP)
        ''').fetchone()[0]
        
        total_users = db.c.execute('SELECT COUNT(*) FROM USERS').fetchone()[0]
        
        await bot.send_message(
            m.chat.id,
            f"<b>💎 Статистика подписок:</b>\n\n"
            f"✅ Активных подписок: {active_subs}\n"
            f"👥 Всего пользователей: {total_users}\n"
            f"📊 Конверсия: {(active_subs/total_users*100):.1f}% " if total_users > 0 else "📊 Конверсия: 0%"
        )
    
    elif 'admin_grant_sub' == c.data and db.is_admin(m.from_user.id):
        await bot.send_message(
            m.chat.id,
            "<b>🎁 Выдать подписку</b>\n\n"
            "👤 Введите username пользователя (без @):\n\n"
            "Пример: username_user",
            parse_mode='HTML'
        )
        await AdminStates.waiting_username.set()
    
    elif 'admin_revoke_sub' == c.data and db.is_admin(m.from_user.id):
        await bot.send_message(
            m.chat.id,
            "<b>❌ Отозвать подписку</b>\n\n"
            "👤 Введите username или ID пользователя:\n\n"
            "Примеры:\n"
            "• username_user\n"
            "• @username_user\n" 
            "• 123456789",
            parse_mode='HTML'
        )
        await AdminStates.waiting_revoke_username.set()
    
    elif 'admin_trial_requests' == c.data and db.is_admin(m.from_user.id):
        # Получаем все ожидающие заявки
        pending_requests = db.get_pending_trial_requests()
        
        if not pending_requests:
            await bot.send_message(
                m.chat.id,
                "<b>📋 Заявки на пробный период</b>\n\n"
                "📭 Нет ожидающих заявок\n\n"
                "Все заявки обработаны или пока никто не подавал заявки.",
                parse_mode='HTML'
            )
            return
        
        # Создаем клавиатуру с заявками
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        
        for request_id, user_id, username, request_date in pending_requests:
            button_text = f"🆔 {user_id} | @{username if username else 'без username'}"
            keyboard.row(types.InlineKeyboardButton(
                text=button_text,
                callback_data=f"trial_request:{request_id}"
            ))
        
        await bot.send_message(
            m.chat.id,
            f"<b>📋 Заявки на пробный период</b>\n\n"
            f"📊 Всего ожидающих заявок: <b>{len(pending_requests)}</b>\n\n"
            f"👇 Выберите заявку для рассмотрения:",
            reply_markup=keyboard,
            parse_mode='HTML'
        )
    
    elif 'trial_request:' in c.data and db.is_admin(m.from_user.id):
        request_id = int(c.data.split(':')[1])
        
        # Получаем информацию о заявке
        request_info = db.get_trial_request_by_id(request_id)
        
        if not request_info:
            await bot.send_message(
                m.chat.id,
                "❌ Заявка не найдена или уже обработана.",
                parse_mode='HTML'
            )
            return
        
        request_id, user_id, username, status, request_date = request_info
        
        if status != 'pending':
            await bot.send_message(
                m.chat.id,
                f"❌ Заявка уже обработана со статусом: {status}",
                parse_mode='HTML'
            )
            return
        
        # Создаем клавиатуру с кнопками одобрения/отклонения
        keyboard = types.InlineKeyboardMarkup()
        keyboard.row(
            types.InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_trial:{request_id}"),
            types.InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_trial:{request_id}")
        )
        keyboard.row(
            types.InlineKeyboardButton("🔙 Назад к списку", callback_data="admin_trial_requests")
        )
        
        await bot.send_message(
            m.chat.id,
            f"<b>📋 Заявка на пробный период</b>\n\n"
            f"🆔 <b>ID пользователя:</b> {user_id}\n"
            f"👤 <b>Username:</b> @{username if username else 'без username'}\n"
            f"📅 <b>Дата подачи:</b> {request_date}\n"
            f"📊 <b>Статус:</b> ⏳ Ожидает рассмотрения\n\n"
            f"💡 <b>Выберите действие:</b>",
            reply_markup=keyboard,
            parse_mode='HTML'
        )
    
    elif 'approve_trial:' in c.data and db.is_admin(m.from_user.id):
        request_id = int(c.data.split(':')[1])
        
        # Одобряем заявку
        success = db.approve_trial_request(request_id, m.from_user.id)
        
        if success:
            # Получаем информацию о заявке для уведомления
            request_info = db.get_trial_request_by_id(request_id)
            if request_info:
                _, user_id, username, status, request_date = request_info
                
                await bot.send_message(
                    m.chat.id,
                    f"✅ <b>Заявка одобрена!</b>\n\n"
                    f"👤 Пользователю @{username if username else 'без username'} (ID: {user_id})\n"
                    f"🎁 Предоставлен пробный период на 1 день\n"
                    f"📅 Заявка обработана: {request_date}\n\n"
                    f"📬 Пользователь получил уведомление об активации.",
                    parse_mode='HTML'
                )
                
                # Уведомляем пользователя
                try:
                    await bot.send_message(
                        user_id,
                        "🎉 <b>Заявка одобрена!</b>\n\n"
                        "✅ Ваша заявка на пробный период была одобрена\n"
                        "🎁 Вам предоставлен 1 день полного доступа к боту\n"
                        "⏰ Пробный период завершится завтра в это же время\n\n"
                        "🚀 Попробуйте все функции и не забудьте продлить подписку!",
                        parse_mode='HTML'
                    )
                except Exception as e:
                    await bot.send_message(
                        m.chat.id,
                        f"⚠️ Не удалось отправить уведомление пользователю (ID: {user_id})\n"
                        f"Ошибка: {str(e)}",
                        parse_mode='HTML'
                    )
        else:
            await bot.send_message(
                m.chat.id,
                "❌ Ошибка при одобрении заявки. Попробуйте позже.",
                parse_mode='HTML'
            )
    
    elif 'reject_trial:' in c.data and db.is_admin(m.from_user.id):
        request_id = int(c.data.split(':')[1])
        
        # Отклоняем заявку
        success = db.reject_trial_request(request_id, m.from_user.id)
        
        if success:
            # Получаем информацию о заявке для уведомления
            request_info = db.get_trial_request_by_id(request_id)
            if request_info:
                _, user_id, username, status, request_date = request_info
                
                await bot.send_message(
                    m.chat.id,
                    f"❌ <b>Заявка отклонена!</b>\n\n"
                    f"👤 Пользователю @{username if username else 'без username'} (ID: {user_id})\n"
                    f"🚫 Отказано в пробном периоде\n"
                    f"📅 Заявка обработана: {request_date}\n\n"
                    f"📬 Пользователь получил уведомление об отклонении.",
                    parse_mode='HTML'
                )
                
                # Уведомляем пользователя
                try:
                    await bot.send_message(
                        user_id,
                        "❌ <b>Заявка отклонена</b>\n\n"
                        "🚫 Ваша заявка на пробный период была отклонена администратором\n\n"
                        "💰 Для получения доступа к боту приобретите одну из подписок:\n"
                        "📦 14 дней - $3\n"
                        "📦 Месяц - $5\n"
                        "📦 6 месяцев - $8\n"
                        "📦 Год - $12\n"
                        "📦 Навсегда - $15\n\n"
                        "💬 Обратитесь в поддержку для получения дополнительной информации.",
                        parse_mode='HTML'
                    )
                except Exception as e:
                    await bot.send_message(
                        m.chat.id,
                        f"⚠️ Не удалось отправить уведомление пользователю (ID: {user_id})\n"
                        f"Ошибка: {str(e)}",
                        parse_mode='HTML'
                    )
        else:
            await bot.send_message(
                m.chat.id,
                "❌ Ошибка при отклонении заявки. Попробуйте позже.",
                parse_mode='HTML'
            )
    
    elif 'grant_plan:' in c.data and db.is_admin(c.from_user.id):
        plan_id = int(c.data.split(':')[1])
        
        # Проверяем что данные пользователя существуют
        if c.from_user.id not in admin_temp_data:
            await bot.send_message(m.chat.id, "❌ Данные сессии утеряны. Начните заново с выдачи подписки.")
            return
        
        # Обновляем данные, не перезаписывая существующие
        admin_temp_data[c.from_user.id]['plan_id'] = plan_id
        
        plans = db.get_subscription_plans()
        selected_plan = None
        for plan in plans:
            if plan[0] == plan_id:
                selected_plan = plan
                break
        
        if selected_plan:
            username = admin_temp_data[c.from_user.id]['username']
            
            # Создаем клавиатуру подтверждения
            keyboard = types.InlineKeyboardMarkup()
            keyboard.row(
                types.InlineKeyboardButton("✅ Подтвердить", callback_data="confirm_grant"),
                types.InlineKeyboardButton("❌ Отменить", callback_data="cancel_grant")
            )
            
            await bot.send_message(
                m.chat.id,
                f"<b>🎁 Подтверждение выдачи подписки</b>\n\n"
                f"👤 Пользователь: @{username}\n"
                f"📦 План: {selected_plan[1]} (${selected_plan[3]})\n"
                f"⏰ Длительность: {selected_plan[2] if selected_plan[2] else 'Навсегда'} дней\n\n"
                f"❓ Подтвердить выдачу подписки?",
                reply_markup=keyboard
            )
    
    elif 'confirm_grant' == c.data and db.is_admin(c.from_user.id):
        if c.from_user.id not in admin_temp_data:
            await bot.send_message(m.chat.id, "❌ Данные сессии утеряны. Начните заново.")
            return
        
        data = admin_temp_data[c.from_user.id]
        user_id = data['user_id']
        plan_id = data['plan_id']
        username = data['username']
        user_name = data['user_name']
        
        # Выдаем подписку
        subscription_id = db.grant_subscription(user_id, plan_id)
        
        if subscription_id:
            plan = db.c.execute('SELECT name FROM SUBSCRIPTION_PLANS WHERE id = ?', (plan_id,)).fetchone()
            await bot.send_message(
                m.chat.id, 
                f'✅ <b>Подписка успешно выдана!</b>\n\n'
                f'👤 Пользователь: @{username} ({user_name})\n'
                f'📦 План: "{plan[0]}"\n'
                f'🆔 ID: {user_id}'
            )
            
            # Уведомляем пользователя
            try:
                await bot.send_message(
                    user_id,
                    f"🎉 <b>Вам выдана подписка!</b>\n\n"
                    f"📦 План: {plan[0]}\n"
                    f"🎁 Подписка активирована админом\n\n"
                    f"Теперь у вас есть полный доступ ко всем функциям бота!\n"
                    f"Используйте /start для перехода в главное меню."
                )
            except:
                await bot.send_message(m.chat.id, "⚠️ Не удалось уведомить пользователя (возможно, заблокировал бота)")
        else:
            await bot.send_message(m.chat.id, f'❌ Ошибка при выдаче подписки')
        
        # Очищаем временные данные
        if c.from_user.id in admin_temp_data:
            del admin_temp_data[c.from_user.id]
    
    elif 'cancel_grant' == c.data and db.is_admin(c.from_user.id):
        await bot.send_message(m.chat.id, "❌ Выдача подписки отменена")
        # Очищаем временные данные
        if c.from_user.id in admin_temp_data:
            del admin_temp_data[c.from_user.id]
    
    elif 'confirm_revoke' == c.data and db.is_admin(c.from_user.id):
        if c.from_user.id not in admin_temp_data:
            await bot.send_message(m.chat.id, "❌ Данные сессии утеряны. Начните заново.")
            return
        
        data = admin_temp_data[c.from_user.id]
        user_id = data['revoke_user_id']
        username = data['revoke_username']
        user_name = data['revoke_user_name']
        plan_name = data['subscription_plan']
        
        # Отзываем подписку
        success = db.revoke_subscription(user_id)
        
        if success:
            # Получаем текущую дату
            current_date = db.c.execute("SELECT datetime('now')").fetchone()[0]
            
            await bot.send_message(
                m.chat.id,
                f'✅ <b>Подписка успешно отозвана!</b>\n\n'
                f'👤 Пользователь: @{username or "без username"} ({user_name})\n'
                f'📦 Отозванный план: "{plan_name}"\n'
                f'🆔 ID: {user_id}\n\n'
                f'⏰ Дата отзыва: {current_date}',
                parse_mode='HTML'
            )
            
            # Уведомляем пользователя
            try:
                await bot.send_message(
                    user_id,
                    f"⚠️ <b>Ваша подписка была отозвана</b>\n\n"
                    f"📦 План: {plan_name}\n"
                    f"🔒 Доступ к функциям ограничен\n\n"
                    f"Для восстановления доступа приобретите новую подписку.",
                    parse_mode='HTML'
                )
            except:
                await bot.send_message(m.chat.id, "⚠️ Не удалось уведомить пользователя (возможно, заблокировал бота)")
        else:
            await bot.send_message(
                m.chat.id, 
                f'❌ Ошибка при отзыве подписки\n\n'
                f'Возможные причины:\n'
                f'• У пользователя нет активной подписки\n'
                f'• Ошибка базы данных'
            )
        
        # Очищаем временные данные
        if c.from_user.id in admin_temp_data:
            del admin_temp_data[c.from_user.id]
    
    elif 'cancel_revoke' == c.data and db.is_admin(c.from_user.id):
        await bot.send_message(m.chat.id, "❌ Отзыв подписки отменен")
        # Очищаем временные данные
        if c.from_user.id in admin_temp_data:
            del admin_temp_data[c.from_user.id]

@dp.message_handler(content_types=["photo"])
async def download_photo(m: types.Message):
    result = await m.photo[-1].download()
    db.change_photo(result.name)
    await bot.send_message(m.chat.id, '🏙 Фото было успешно обновлено.')

@dp.message_handler(content_types=["video"])
async def download_video(m: types.Message):
    result = await m.video.download()
    db.change_photo(result.name)
    await bot.send_message(m.chat.id, '🏙 Фото было успешно обновлено.')

async def setup_menu_button():
    """Настройка кнопки Меню внизу экрана Telegram"""
    try:
        from aiogram.types import MenuButtonWebApp
        
        # Создаем Menu Button для Mini App
        import os
        domain = os.environ.get('REPLIT_DEV_DOMAIN', '7660b81b-8bfd-4747-a05f-ee20eebdf8fc-00-2bc5zpha2m9nc.janeway.replit.dev')
        webapp_url = f"https://{domain}:5000"
        
        menu_button = MenuButtonWebApp(
            text="Mini App",
            web_app=WebAppInfo(url=webapp_url)
        )
        
        print(f"🌐 Mini App URL: {webapp_url}")
        
        # Устанавливаем Menu Button для всех чатов (по умолчанию)
        await bot.set_chat_menu_button(menu_button=menu_button)
        print("✅ Menu Button успешно настроена!")
        
    except Exception as e:
        print(f"❌ Ошибка настройки Menu Button: {e}")

async def start_spam(x):
    # Настраиваем Menu Button при запуске
    await setup_menu_button()
    
    if db.settings()[4] == 1:
        spam_list = []
        for i in await user.get_chats():
            try:
                addit_text = db.get_additional_text(i['id'])[0]
            except:
                addit_text = ''
            i['text'] = addit_text
            spam_list.append(i)
        settings = db.settings()
        tksNumber = asyncio.create_task(user.spamming(spam_list, settings, db))

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True, on_startup=start_spam)
