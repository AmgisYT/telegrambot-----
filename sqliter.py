import sqlite3
import config

class DBConnection(object):
    def __init__(self):
        self.conn = sqlite3.connect(f'{config.DIR}database.db', check_same_thread=False)
        self.c = self.conn.cursor()
        self.update_db()  # Добавляем вызов метода для обновления структуры таблицы
    
    def update_db(self):
        # Добавляем столбцы, если они еще не существуют
        try:
            self.c.execute('ALTER TABLE CHANNELS ADD COLUMN SPAM_ENABLED INTEGER DEFAULT 1')
        except sqlite3.OperationalError:
            pass  # Колонка уже существует

        try:
            self.c.execute('ALTER TABLE CHANNELS ADD COLUMN TIMEOUT INTEGER DEFAULT 5')
        except sqlite3.OperationalError:
            pass  # Колонка уже существует

        # Создаем таблицы для системы подписок
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS USERS (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                is_admin INTEGER DEFAULT 0,
                registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS SUBSCRIPTION_PLANS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                duration_days INTEGER NOT NULL,
                price_usd REAL NOT NULL,
                description TEXT
            )
        ''')
        
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS SUBSCRIPTIONS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                plan_id INTEGER NOT NULL,
                start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                end_date TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                crypto_bot_invoice_id TEXT,
                payment_status TEXT DEFAULT 'pending',
                FOREIGN KEY (user_id) REFERENCES USERS (user_id),
                FOREIGN KEY (plan_id) REFERENCES SUBSCRIPTION_PLANS (id)
            )
        ''')
        
        # Создаем таблицу для индивидуальных аккаунтов пользователей
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS USER_ACCOUNTS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                phone_number TEXT,
                session_data TEXT,
                account_name TEXT,
                is_active INTEGER DEFAULT 0,
                is_selected INTEGER DEFAULT 0,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_used TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES USERS (user_id)
            )
        ''')
        
        # Создаем таблицу для персональных настроек пользователей
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS USER_SETTINGS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                post_text TEXT DEFAULT 'Ваш рекламный пост здесь...',
                post_photo TEXT DEFAULT '',
                post_video TEXT DEFAULT '',
                delay_minutes INTEGER DEFAULT 5,
                spam_mode_enabled INTEGER DEFAULT 0,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES USERS (user_id)
            )
        ''')
        
        # Создаем таблицу для выбранных чатов каждого пользователя
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS USER_SELECTED_CHATS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                channel_id TEXT NOT NULL,
                is_selected INTEGER DEFAULT 1,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES USERS (user_id),
                UNIQUE(user_id, channel_id)
            )
        ''')
        
        # Создаем таблицу для заявок на пробный период
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS TRIAL_REQUESTS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                status TEXT DEFAULT 'pending',
                request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                admin_response_date TIMESTAMP,
                admin_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES USERS (user_id),
                FOREIGN KEY (admin_id) REFERENCES USERS (user_id)
            )
        ''')

        # Заполняем тарифные планы только если их еще нет
        # Проверяем есть ли уже планы в таблице
        existing_plans = self.c.execute('SELECT COUNT(*) FROM SUBSCRIPTION_PLANS WHERE name != "Пробный период"').fetchone()[0]
        
        if existing_plans == 0:
            plans = [
                ('14 дней', 14, 3.0, '14 дней полного доступа'),
                ('Месяц', 30, 5.0, '1 месяц полного доступа'),
                ('6 месяцев', 180, 8.0, '6 месяцев полного доступа'),
                ('Год', 365, 12.0, '1 год полного доступа'),
                ('Навсегда', 999999, 15.0, 'Навсегда полный доступ')
            ]
            
            for plan in plans:
                self.c.execute('''
                    INSERT INTO SUBSCRIPTION_PLANS (name, duration_days, price_usd, description)
                    VALUES (?, ?, ?, ?)
                ''', plan)
        
        self.conn.commit()
    
    def add_additional_text(self, id , text):
        table = self.c.execute(f'SELECT ADDITIONAL FROM CHANNELS WHERE CHANNEL = "{id}"').fetchone()
        if table == None:
            self.c.execute(f'INSERT INTO CHANNELS(CHANNEL, ADDITIONAL) VALUES (?,?)', [str(id), str(text)])
        else:
            self.c.execute(f'UPDATE CHANNELS SET ADDITIONAL = (?) WHERE CHANNEL = (?)', [str(text),str(id)])
        self.conn.commit()
    
    def get_additional_text(self, id):
        table = self.c.execute(f'SELECT ADDITIONAL FROM CHANNELS WHERE CHANNEL = "{id}"').fetchone()
        return table
    
    def change_text(self, text):
        self.c.execute(f'UPDATE SETTINGS SET TEXT = (?) WHERE ID = (?)', [str(text), 1])
        self.conn.commit()
    
    def change_photo(self, name):
        self.c.execute(f'UPDATE SETTINGS SET PHOTO = (?) WHERE ID = (?)', [str(name), 1])
        self.conn.commit()
    
    def settings(self):
        table = self.c.execute(f'SELECT * FROM SETTINGS WHERE ID = (?)', [1]).fetchone()
        return table
    
    def channels(self):
        """Получает все каналы из базы данных"""
        try:
            channels = self.c.execute('SELECT * FROM CHANNELS').fetchall()
            return channels
        except Exception as e:
            print(f"Ошибка получения каналов: {e}")
            return []
    
    def get_user_selected_chats(self, user_id):
        """Получает выбранные чаты пользователя для рассылки"""
        try:
            self.c.execute('''
                SELECT c.*, usc.is_selected 
                FROM CHANNELS c
                LEFT JOIN USER_SELECTED_CHATS usc ON c.CHANNEL = usc.channel_id AND usc.user_id = ?
                ORDER BY c.CHANNEL
            ''', (user_id,))
            result = self.c.fetchall()
            
            # Если у пользователя нет записей в USER_SELECTED_CHATS, создаем их для всех чатов
            if not any(row[-1] is not None for row in result):
                all_channels = self.channels()
                for channel in all_channels:
                    self.set_chat_selection(user_id, channel[0], True)  # По умолчанию все чаты выбраны
                # Повторно получаем данные
                return self.get_user_selected_chats(user_id)
            
            return result
        except Exception as e:
            print(f"Ошибка получения выбранных чатов: {e}")
            return []
    
    def get_selected_chats_only(self, user_id):
        """Получает только выбранные чаты пользователя (для рассылки)"""
        try:
            self.c.execute('''
                SELECT c.*
                FROM CHANNELS c
                INNER JOIN USER_SELECTED_CHATS usc ON c.CHANNEL = usc.channel_id 
                WHERE usc.user_id = ? AND usc.is_selected = 1
                ORDER BY c.CHANNEL
            ''', (user_id,))
            return self.c.fetchall()
        except Exception as e:
            print(f"Ошибка получения выбранных чатов: {e}")
            return []
    
    def toggle_chat_selection(self, user_id, channel_id):
        """Переключает выбор чата для пользователя"""
        try:
            # Проверяем текущее состояние
            self.c.execute('''
                SELECT is_selected FROM USER_SELECTED_CHATS 
                WHERE user_id = ? AND channel_id = ?
            ''', (user_id, channel_id))
            result = self.c.fetchone()
            
            if result:
                # Переключаем состояние
                new_state = 0 if result[0] == 1 else 1
                self.c.execute('''
                    UPDATE USER_SELECTED_CHATS 
                    SET is_selected = ? 
                    WHERE user_id = ? AND channel_id = ?
                ''', (new_state, user_id, channel_id))
            else:
                # Создаем новую запись как выбранную
                self.c.execute('''
                    INSERT INTO USER_SELECTED_CHATS (user_id, channel_id, is_selected) 
                    VALUES (?, ?, 1)
                ''', (user_id, channel_id))
            
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка переключения выбора чата: {e}")
            return False
    
    def set_chat_selection(self, user_id, channel_id, is_selected):
        """Устанавливает состояние выбора чата для пользователя"""
        try:
            self.c.execute('''
                INSERT OR REPLACE INTO USER_SELECTED_CHATS (user_id, channel_id, is_selected) 
                VALUES (?, ?, ?)
            ''', (user_id, channel_id, int(is_selected)))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка установки выбора чата: {e}")
            return False
    
    
    def get_user_chats_count(self, user_id):
        """Получает количество выбранных чатов пользователя"""
        try:
            selected_chats = self.get_selected_chats_only(user_id)
            return len(selected_chats)
        except Exception as e:
            print(f"Ошибка подсчета чатов: {e}")
            return 0
    
    def setSpam(self, spam):
        self.c.execute(f'UPDATE SETTINGS SET SPAM = (?) WHERE ID = (?)', [spam, 1])
        self.conn.commit()
    
    def setTimeOut(self, time):
        self.c.execute(f'UPDATE SETTINGS SET TIMEOUT = (?) WHERE ID = (?)', [time, 1])
        self.conn.commit()
    
    # New methods
    def stop_spam_for_channel(self, channel_id):
        self.c.execute(f'UPDATE CHANNELS SET SPAM_ENABLED = 0 WHERE CHANNEL = (?)', [str(channel_id)])
        self.conn.commit()
    
    def set_channel_timeout(self, channel_id, timeout):
        self.c.execute(f'UPDATE CHANNELS SET TIMEOUT = (?) WHERE CHANNEL = (?)', [timeout, str(channel_id)])
        self.conn.commit()
    
    # Методы для работы с пользователями
    def add_user(self, user_id, username=None, first_name=None, last_name=None):
        """Добавляет пользователя в базу данных"""
        is_admin = 1 if user_id == config.ADMIN else 0
        self.c.execute('''
            INSERT OR REPLACE INTO USERS (user_id, username, first_name, last_name, is_admin, last_activity)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (user_id, username, first_name, last_name, is_admin))
        self.conn.commit()
    
    def get_user(self, user_id):
        """Получает данные пользователя"""
        self.c.execute('SELECT * FROM USERS WHERE user_id = ?', (user_id,))
        return self.c.fetchone()
    
    def get_all_users(self):
        """Получает всех пользователей"""
        self.c.execute('SELECT * FROM USERS ORDER BY registration_date DESC')
        return self.c.fetchall()
    
    def update_last_activity(self, user_id):
        """Обновляет время последней активности пользователя"""
        self.c.execute('UPDATE USERS SET last_activity = CURRENT_TIMESTAMP WHERE user_id = ?', (user_id,))
        self.conn.commit()
    
    # Методы для работы с подписками
    def get_subscription_plans(self):
        """Получает все тарифные планы (исключая пробный период)"""
        self.c.execute('SELECT * FROM SUBSCRIPTION_PLANS WHERE name != "Пробный период" ORDER BY price_usd')
        return self.c.fetchall()
    
    def get_user_subscription(self, user_id):
        """Получает активную подписку пользователя"""
        self.c.execute('''
            SELECT s.*, sp.name, sp.duration_days, sp.price_usd 
            FROM SUBSCRIPTIONS s
            JOIN SUBSCRIPTION_PLANS sp ON s.plan_id = sp.id
            WHERE s.user_id = ? AND s.is_active = 1 AND s.payment_status = 'paid' AND 
                  (s.end_date IS NULL OR s.end_date > CURRENT_TIMESTAMP)
            ORDER BY s.start_date DESC
            LIMIT 1
        ''', (user_id,))
        return self.c.fetchone()
    
    def create_subscription(self, user_id, plan_id, crypto_bot_invoice_id=None):
        """Создает новую подписку"""
        # Деактивируем старые подписки
        self.c.execute('UPDATE SUBSCRIPTIONS SET is_active = 0 WHERE user_id = ?', (user_id,))
        
        # Получаем план подписки
        self.c.execute('SELECT duration_days FROM SUBSCRIPTION_PLANS WHERE id = ?', (plan_id,))
        plan = self.c.fetchone()
        
        if plan:
            duration_days = plan[0]
            if duration_days == 999999:  # Навсегда
                end_date = None
            else:
                end_date = f"datetime('now', '+{duration_days} days')"
            
            # Создаем новую подписку (НЕ АКТИВНУЮ до оплаты)
            if end_date:
                self.c.execute('''
                    INSERT INTO SUBSCRIPTIONS 
                    (user_id, plan_id, end_date, is_active, crypto_bot_invoice_id, payment_status)
                    VALUES (?, ?, datetime('now', '+{} days'), 0, ?, 'pending')
                '''.format(duration_days), (user_id, plan_id, crypto_bot_invoice_id))
            else:
                self.c.execute('''
                    INSERT INTO SUBSCRIPTIONS 
                    (user_id, plan_id, is_active, crypto_bot_invoice_id, payment_status)
                    VALUES (?, ?, 0, ?, 'pending')
                ''', (user_id, plan_id, crypto_bot_invoice_id))
            
            self.conn.commit()
            return self.c.lastrowid
        return None
    
    def activate_subscription(self, subscription_id):
        """Активирует подписку после оплаты"""
        self.c.execute('''
            UPDATE SUBSCRIPTIONS 
            SET payment_status = 'paid', is_active = 1
            WHERE id = ?
        ''', (subscription_id,))
        self.conn.commit()
    
    
    def find_user_by_username_or_id(self, search_term):
        """Ищет пользователя по username или user_id"""
        # Пытаемся найти по user_id (если search_term - число)
        try:
            user_id = int(search_term)
            self.c.execute('SELECT user_id, username, first_name, last_name FROM USERS WHERE user_id = ?', (user_id,))
            result = self.c.fetchone()
            if result:
                return result
        except ValueError:
            pass
        
        # Ищем по username (убираем @ если есть)
        username = search_term.lstrip('@').lower()
        self.c.execute('SELECT user_id, username, first_name, last_name FROM USERS WHERE LOWER(username) = ?', (username,))
        return self.c.fetchone()
    
    def has_active_subscription(self, user_id):
        """Проверяет, есть ли у пользователя активная подписка"""
        subscription = self.get_user_subscription(user_id)
        return subscription is not None
    
    def is_admin(self, user_id):
        """Проверяет, является ли пользователь админом"""
        # Список всех админов
        admin_ids = [
            config.ADMIN,  # Основной админ из config
            7043428444,    # qwertytonmil (владелец бота)
        ]
        return user_id in admin_ids
    
    # Методы для работы с индивидуальными аккаунтами пользователей
    def add_user_account(self, user_id, phone_number, session_data, account_name):
        """Добавляет новый аккаунт пользователя"""
        self.c.execute('''
            INSERT INTO USER_ACCOUNTS (user_id, phone_number, session_data, account_name, is_active)
            VALUES (?, ?, ?, ?, 1)
        ''', (user_id, phone_number, session_data, account_name))
        self.conn.commit()
        return self.c.lastrowid
    
    def get_user_accounts(self, user_id):
        """Получает все аккаунты пользователя"""
        self.c.execute('''
            SELECT id, phone_number, account_name, is_active, is_selected, created_date
            FROM USER_ACCOUNTS 
            WHERE user_id = ?
            ORDER BY created_date DESC
        ''', (user_id,))
        return self.c.fetchall()
    
    def get_selected_account(self, user_id):
        """Получает выбранный аккаунт пользователя для рассылки"""
        self.c.execute('''
            SELECT id, phone_number, session_data, account_name
            FROM USER_ACCOUNTS 
            WHERE user_id = ? AND is_selected = 1 AND is_active = 1
            LIMIT 1
        ''', (user_id,))
        return self.c.fetchone()
    
    def select_account(self, user_id, account_id):
        """Выбирает аккаунт для рассылки"""
        # Снимаем выбор со всех аккаунтов пользователя
        self.c.execute('UPDATE USER_ACCOUNTS SET is_selected = 0 WHERE user_id = ?', (user_id,))
        
        # Выбираем нужный аккаунт
        self.c.execute('''
            UPDATE USER_ACCOUNTS 
            SET is_selected = 1, last_used = CURRENT_TIMESTAMP
            WHERE user_id = ? AND id = ?
        ''', (user_id, account_id))
        self.conn.commit()
    
    def deactivate_account(self, user_id, account_id):
        """Деактивирует аккаунт пользователя"""
        self.c.execute('''
            UPDATE USER_ACCOUNTS 
            SET is_active = 0, is_selected = 0
            WHERE user_id = ? AND id = ?
        ''', (user_id, account_id))
        self.conn.commit()
    
    def delete_user_account(self, user_id, account_id):
        """Удаляет аккаунт пользователя"""
        self.c.execute('DELETE FROM USER_ACCOUNTS WHERE user_id = ? AND id = ?', (user_id, account_id))
        self.conn.commit()
    
    # Методы для работы с персональными настройками пользователей
    def get_user_settings(self, user_id):
        """Получает персональные настройки пользователя"""
        self.c.execute('''
            SELECT post_text, post_photo, post_video, delay_minutes, spam_mode_enabled
            FROM USER_SETTINGS WHERE user_id = ?
        ''', (user_id,))
        settings = self.c.fetchone()
        
        if not settings:
            # Создаем дефолтные настройки если их нет
            self.create_default_user_settings(user_id)
            return self.get_user_settings(user_id)
        
        return settings
    
    def create_default_user_settings(self, user_id):
        """Создает дефолтные настройки для пользователя"""
        self.c.execute('''
            INSERT OR REPLACE INTO USER_SETTINGS 
            (user_id, post_text, post_photo, post_video, delay_minutes, spam_mode_enabled)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            'Ваш рекламный пост здесь...\n\nТеперь у каждого пользователя индивидуальные настройки! 🎯',
            '',  # post_photo
            '',  # post_video
            5,   # delay_minutes (5 минут по умолчанию)
            0    # spam_mode_enabled
        ))
        self.conn.commit()
    
    def update_user_post_text(self, user_id, post_text):
        """Обновляет текст поста пользователя"""
        self.c.execute('''
            UPDATE USER_SETTINGS 
            SET post_text = ?, updated_date = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (post_text, user_id))
        self.conn.commit()
    
    def update_user_post_media(self, user_id, post_photo='', post_video=''):
        """Обновляет медиа файлы поста пользователя"""
        self.c.execute('''
            UPDATE USER_SETTINGS 
            SET post_photo = ?, post_video = ?, updated_date = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (post_photo, post_video, user_id))
        self.conn.commit()
    
    def update_user_delay(self, user_id, delay_minutes):
        """Обновляет задержку рассылки пользователя"""
        self.c.execute('''
            UPDATE USER_SETTINGS 
            SET delay_minutes = ?, updated_date = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (delay_minutes, user_id))
        self.conn.commit()
    
    def toggle_user_spam_mode(self, user_id, enabled):
        """Включает/выключает режим спама для пользователя"""
        self.c.execute('''
            UPDATE USER_SETTINGS 
            SET spam_mode_enabled = ?, updated_date = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (enabled, user_id))
        self.conn.commit()
    
    # Методы для работы с заявками на пробный период
    def create_trial_request(self, user_id, username):
        """Создает заявку на пробный период"""
        try:
            # Проверяем не подавал ли пользователь уже заявку
            existing = self.c.execute(
                'SELECT id FROM TRIAL_REQUESTS WHERE user_id = ?',
                (user_id,)
            ).fetchone()
            
            if existing:
                return False  # Заявка уже существует
            
            self.c.execute('''
                INSERT INTO TRIAL_REQUESTS (user_id, username, status)
                VALUES (?, ?, 'pending')
            ''', (user_id, username))
            self.conn.commit()
            return self.c.lastrowid
        except Exception:
            return False
    
    def get_pending_trial_requests(self):
        """Получает все ожидающие заявки на пробный период"""
        self.c.execute('''
            SELECT id, user_id, username, request_date 
            FROM TRIAL_REQUESTS 
            WHERE status = 'pending'
            ORDER BY request_date ASC
        ''')
        return self.c.fetchall()
    
    def approve_trial_request(self, request_id, admin_id):
        """Одобряет заявку на пробный период"""
        try:
            # Получаем информацию о заявке
            request = self.c.execute(
                'SELECT user_id FROM TRIAL_REQUESTS WHERE id = ? AND status = "pending"',
                (request_id,)
            ).fetchone()
            
            if not request:
                return False
            
            user_id = request[0]
            
            # Получаем ID пробного плана
            trial_plan = self.c.execute(
                "SELECT id FROM SUBSCRIPTION_PLANS WHERE name = 'Пробный период'"
            ).fetchone()
            
            if not trial_plan:
                return False
            
            trial_plan_id = trial_plan[0]
            
            # Создаем подписку
            subscription_id = self.create_subscription(
                user_id=user_id,
                plan_id=trial_plan_id,
                crypto_bot_invoice_id=None
            )
            
            if subscription_id:
                # Активируем подписку на 1 день
                self.c.execute('''
                    UPDATE SUBSCRIPTIONS 
                    SET is_active = 1, 
                        payment_status = 'paid',
                        start_date = datetime('now'),
                        end_date = datetime('now', '+1 day')
                    WHERE id = ?
                ''', (subscription_id,))
                
                # Обновляем статус заявки
                self.c.execute('''
                    UPDATE TRIAL_REQUESTS 
                    SET status = 'approved', 
                        admin_response_date = datetime('now'),
                        admin_id = ?
                    WHERE id = ?
                ''', (admin_id, request_id))
                
                self.conn.commit()
                return True
            
            return False
        except Exception:
            return False
    
    def reject_trial_request(self, request_id, admin_id):
        """Отклоняет заявку на пробный период"""
        try:
            self.c.execute('''
                UPDATE TRIAL_REQUESTS 
                SET status = 'rejected', 
                    admin_response_date = datetime('now'),
                    admin_id = ?
                WHERE id = ? AND status = 'pending'
            ''', (admin_id, request_id))
            self.conn.commit()
            return self.c.rowcount > 0
        except Exception:
            return False
    
    def get_trial_request_by_id(self, request_id):
        """Получает заявку по ID"""
        self.c.execute('''
            SELECT id, user_id, username, status, request_date 
            FROM TRIAL_REQUESTS 
            WHERE id = ?
        ''', (request_id,))
        return self.c.fetchone()
    
    def add_user_chat(self, user_id, chat_link):
        """Добавляет чат для пользователя"""
        try:
            self.c.execute('''
                INSERT OR IGNORE INTO USER_SELECTED_CHATS (user_id, channel_id, is_selected)
                VALUES (?, ?, 1)
            ''', (user_id, chat_link))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error adding user chat: {e}")
            return False
    
    def toggle_user_chat_selection(self, user_id, chat_id, is_selected):
        """Переключает выбор чата для пользователя"""
        try:
            self.c.execute('''
                UPDATE USER_SELECTED_CHATS 
                SET is_selected = ?
                WHERE user_id = ? AND channel_id = ?
            ''', (is_selected, user_id, chat_id))
            self.conn.commit()
            return self.c.rowcount > 0
        except Exception as e:
            print(f"Error toggling chat selection: {e}")
            return False
    
    def grant_subscription(self, user_id, plan_id):
        """Выдает подписку пользователю"""
        try:
            # Получаем план
            plan = self.c.execute('''
                SELECT duration_days FROM SUBSCRIPTION_PLANS WHERE id = ?
            ''', (plan_id,)).fetchone()
            
            if not plan:
                return False
            
            # Создаем подписку
            subscription_id = self.create_subscription(
                user_id=user_id,
                plan_id=plan_id,
                crypto_bot_invoice_id=None
            )
            
            if subscription_id:
                # Активируем подписку
                self.c.execute('''
                    UPDATE SUBSCRIPTIONS 
                    SET is_active = 1, 
                        payment_status = 'paid',
                        start_date = datetime('now'),
                        end_date = datetime('now', '+{} days')
                    WHERE id = ?
                '''.format(plan[0]), (subscription_id,))
                
                self.conn.commit()
                return True
            
            return False
        except Exception as e:
            print(f"Error granting subscription: {e}")
            return False
    
    def revoke_subscription(self, user_id):
        """Отзывает подписку у пользователя"""
        try:
            self.c.execute('''
                UPDATE SUBSCRIPTIONS 
                SET is_active = 0, end_date = datetime('now')
                WHERE user_id = ? AND is_active = 1
            ''', (user_id,))
            self.conn.commit()
            return self.c.rowcount > 0
        except Exception as e:
            print(f"Error revoking subscription: {e}")
            return False
    
    
    def __del__(self):
        self.c.close()
        self.conn.close()

# Пример использования:
db = DBConnection()
