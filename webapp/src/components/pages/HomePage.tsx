import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTelegram } from '../../hooks/useTelegram';
import { api } from '../../api/client';
import type { User, SpamStatus } from '../../types/api';
import { 
  User as UserIcon, 
  Clock, 
  CheckCircle, 
  XCircle,
  Play,
  Pause,
  MessageSquare,
  Users
} from 'lucide-react';

const HomePage: React.FC = () => {
  const { user: telegramUser, hapticFeedback, showAlert } = useTelegram();
  const [user, setUser] = useState<User | null>(null);
  const [spamStatus, setSpamStatus] = useState<SpamStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const loadUserData = async () => {
      if (!telegramUser) return;

      try {
        const [userData, spamData] = await Promise.all([
          api.getUser(telegramUser.id),
          api.getSpamStatus(telegramUser.id)
        ]);
        
        setUser(userData);
        setSpamStatus(spamData);
      } catch (error) {
        console.error('Failed to load user data:', error);
        showAlert('Ошибка загрузки данных пользователя');
      } finally {
        setLoading(false);
      }
    };

    loadUserData();
  }, [telegramUser, showAlert]);

  const handleNavigate = (path: string) => {
    hapticFeedback('light');
    navigate(path);
  };

  const getSubscriptionStatusText = (status: string) => {
    switch (status) {
      case 'active':
        return 'Активна';
      case 'expired':
        return 'Истекла';
      default:
        return 'Отсутствует';
    }
  };

  const getSubscriptionStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return 'status-active';
      case 'expired':
        return 'status-expired';
      default:
        return 'status-pending';
    }
  };

  if (loading) {
    return (
      <div className="container py-6">
        <div className="flex items-center justify-center min-h-[50vh]">
          <div className="loading"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="container py-6">
      <div className="fade-in">
        {/* Welcome Section */}
        <div className="card mb-6">
          <div className="flex items-center gap-4 mb-4">
            <div className="w-12 h-12 bg-[var(--tg-button-color)] rounded-full flex items-center justify-center text-white text-xl">
              {telegramUser?.first_name?.[0] || <UserIcon size={24} />}
            </div>
            <div>
              <h1 className="text-xl font-bold">
                Привет, {telegramUser?.first_name || 'Пользователь'}!
              </h1>
              <p className="text-[var(--tg-hint-color)] text-sm">
                Telegram Spam Bot Dashboard
              </p>
            </div>
          </div>
          
          {/* Subscription Status */}
          <div className="flex items-center justify-between p-3 bg-[var(--tg-bg-color)] rounded-lg">
            <div className="flex items-center gap-2">
              <CheckCircle size={20} className="text-[var(--tg-hint-color)]" />
              <span className="font-medium">Подписка:</span>
            </div>
            <span className={`status-badge ${getSubscriptionStatusColor(user?.subscription_status || 'none')}`}>
              {getSubscriptionStatusText(user?.subscription_status || 'none')}
            </span>
          </div>

          {user?.subscription_end && user.subscription_status === 'active' && (
            <div className="flex items-center gap-2 mt-2 p-3 bg-[var(--tg-bg-color)] rounded-lg">
              <Clock size={20} className="text-[var(--tg-hint-color)]" />
              <span className="text-sm">
                До окончания: {new Date(user.subscription_end).toLocaleDateString('ru')}
              </span>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-2 gap-4 mb-6">
          <button 
            onClick={() => handleNavigate('/subscription')}
            className="card flex flex-col items-center gap-3 py-6 hover:bg-[var(--tg-bg-color)] transition-colors"
          >
            <div className="text-2xl">💳</div>
            <span className="font-medium text-center">Управление подпиской</span>
          </button>

          <button 
            onClick={() => handleNavigate('/chats')}
            className="card flex flex-col items-center gap-3 py-6 hover:bg-[var(--tg-bg-color)] transition-colors"
          >
            <div className="text-2xl">💬</div>
            <span className="font-medium text-center">Мои чаты</span>
          </button>
        </div>

        {/* Spam Status */}
        {user?.subscription_status === 'active' && (
          <div className="card mb-6">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <MessageSquare size={20} />
              Состояние рассылки
            </h2>
            
            {spamStatus?.is_running ? (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-green-600">
                  <Play size={16} />
                  <span className="font-medium">Рассылка активна</span>
                </div>
                
                <div className="text-sm text-[var(--tg-hint-color)]">
                  <p>Отправлено сообщений: {spamStatus.messages_sent}</p>
                  <p>Целевых чатов: {spamStatus.target_chats.length}</p>
                  {spamStatus.current_chat && (
                    <p>Текущий чат: {spamStatus.current_chat}</p>
                  )}
                </div>

                <button 
                  onClick={() => handleNavigate('/spam')}
                  className="btn btn-warning w-full"
                >
                  <Pause size={16} />
                  Управление рассылкой
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-[var(--tg-hint-color)]">
                  <Pause size={16} />
                  <span>Рассылка неактивна</span>
                </div>
                
                <button 
                  onClick={() => handleNavigate('/spam')}
                  className="btn btn-primary w-full"
                >
                  <Play size={16} />
                  Запустить рассылку
                </button>
              </div>
            )}
          </div>
        )}

        {/* No Subscription Message */}
        {user?.subscription_status !== 'active' && (
          <div className="card text-center">
            <div className="text-4xl mb-4">🔒</div>
            <h2 className="text-lg font-semibold mb-2">Требуется подписка</h2>
            <p className="text-[var(--tg-hint-color)] mb-4">
              Для использования функций рассылки необходимо оформить подписку
            </p>
            <button 
              onClick={() => handleNavigate('/subscription')}
              className="btn btn-primary w-full"
            >
              Оформить подписку
            </button>
          </div>
        )}

        {/* Admin Quick Access */}
        {user?.is_admin && (
          <div className="card mt-6">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              👑 Панель администратора
            </h2>
            <button 
              onClick={() => handleNavigate('/admin')}
              className="btn btn-secondary w-full"
            >
              <Users size={16} />
              Управление пользователями
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default HomePage;