import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTelegram } from '../../hooks/useTelegram';
import { api } from '../../api/client';
import { 
  Calendar,
  CheckCircle,
  XCircle,
  Clock,
  Zap,
  MessageSquare,
  Settings,
  Star,
  Users,
  TrendingUp,
  Play,
  CreditCard
} from 'lucide-react';
import { clsx } from 'clsx';

interface UserData {
  user_id: number;
  username?: string;
  first_name?: string;
  subscription_status: string;
  subscription_end?: string;
  is_admin: boolean;
}

const NewHomePage: React.FC = () => {
  const { user: telegramUser, hapticFeedback } = useTelegram();
  const [userData, setUserData] = useState<UserData | null>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchUserData = async () => {
      if (!telegramUser) return;
      
      try {
        const user = await api.getUser(telegramUser.id);
        setUserData(user);
      } catch (error) {
        console.error('Failed to fetch user data:', error);
        setUserData({
          user_id: telegramUser.id,
          username: telegramUser.username,
          first_name: telegramUser.first_name,
          subscription_status: 'none',
          is_admin: false
        });
      } finally {
        setLoading(false);
      }
    };

    fetchUserData();
  }, [telegramUser]);

  const handleNavigateToSubscription = () => {
    hapticFeedback('light');
    navigate('/subscription');
  };

  const handleNavigateToSpam = () => {
    hapticFeedback('light');
    navigate('/spam');
  };

  const handleNavigateToChats = () => {
    hapticFeedback('light');
    navigate('/chats');
  };

  if (loading) {
    return (
      <div className="tg-loading-page">
        <div className="tg-loading tg-loading-lg"></div>
        <span className="tg-text-sm tg-text-secondary">Загрузка...</span>
      </div>
    );
  }

  const hasActiveSubscription = userData?.subscription_status === 'active';
  
  // Calculate subscription duration
  const getSubscriptionDuration = () => {
    if (!hasActiveSubscription || !userData?.subscription_end) {
      return 'Не активирована';
    }
    
    const endDate = new Date(userData.subscription_end);
    const now = new Date();
    const diffTime = endDate.getTime() - now.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays <= 0) return 'Истекла';
    if (diffDays === 1) return '1 день';
    if (diffDays < 5) return `${diffDays} дня`;
    return `${diffDays} дней`;
  };

  const subscriptionDuration = getSubscriptionDuration();

  return (
    <div className="tg-min-h-screen tg-fade-in">
      <div className="tg-container tg-py-6">
        {/* Welcome Section */}
        <div className="tg-mb-6">
          <h1 className="tg-text-2xl tg-font-bold tg-text-primary tg-mb-2">
            🚀 Добро пожаловать!
          </h1>
          <p className="tg-text-base tg-text-secondary">
            {userData?.first_name 
              ? `Привет, ${userData.first_name}! Управляйте рассылкой через Mini App`
              : 'Управляйте рассылкой через современный интерфейс'
            }
          </p>
        </div>

        {/* Subscription Status Card */}
        <div className={clsx(
          'tg-card tg-mb-6 tg-transition tg-scale-in',
          hasActiveSubscription 
            ? 'tg-card-success' 
            : 'tg-card-warning'
        )}>
          <div className="tg-flex tg-items-center tg-gap-4 tg-mb-4">
            <div className={clsx(
              'tg-p-3 tg-rounded-lg tg-transition',
              hasActiveSubscription 
                ? 'tg-text-success'
                : 'tg-text-warning'
            )}>
              {hasActiveSubscription ? (
                <Star size={32} />
              ) : (
                <Clock size={32} />
              )}
            </div>
            <div className="tg-flex-1">
              <h2 className="tg-text-xl tg-font-bold tg-text-primary tg-mb-1">
                {hasActiveSubscription ? '✨ Подписка активна' : '⏰ Подписка не активна'}
              </h2>
              <p className="tg-text-base tg-text-secondary">
                {hasActiveSubscription 
                  ? `Осталось: ${subscriptionDuration}` 
                  : 'Активируйте для доступа к функциям'
                }
              </p>
            </div>
          </div>

          <div className="tg-flex tg-items-center tg-gap-3 tg-mb-3">
            <Calendar className={hasActiveSubscription ? 'tg-text-success' : 'tg-text-warning'} size={20} />
            <div>
              <p className="tg-text-sm tg-text-secondary">Длительность:</p>
              <p className={clsx(
                'tg-font-semibold',
                hasActiveSubscription ? 'tg-text-success' : 'tg-text-warning'
              )}>
                {subscriptionDuration}
              </p>
            </div>
          </div>

          {hasActiveSubscription && userData?.subscription_end && (
            <div className="tg-flex tg-items-center tg-gap-3">
              <Clock className="tg-text-accent" size={20} />
              <div>
                <p className="tg-text-sm tg-text-secondary">Действует до:</p>
                <p className="tg-text-accent tg-font-medium">
                  {new Date(userData.subscription_end).toLocaleDateString('ru-RU')}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Quick Actions Grid */}
        <div className="tg-mb-6">
          <h3 className="tg-text-lg tg-font-semibold tg-text-primary tg-mb-4">⚡ Быстрые действия</h3>
          
          <div className="tg-flex tg-flex-col tg-gap-3">
            {!hasActiveSubscription && (
              <button
                onClick={handleNavigateToSubscription}
                className="tg-button tg-button-primary tg-button-full tg-p-5 tg-bounce-in"
              >
                <div className="tg-flex tg-items-center tg-gap-3">
                  <CreditCard size={24} />
                  <div className="tg-text-left">
                    <div className="tg-text-base tg-font-semibold">
                      💳 Активировать подписку
                    </div>
                    <div className="tg-text-sm opacity-90">
                      Получите доступ ко всем функциям рассылки
                    </div>
                  </div>
                </div>
              </button>
            )}

            {hasActiveSubscription && (
              <>
                <button
                  onClick={handleNavigateToSpam}
                  className="tg-button tg-button-success tg-button-full tg-p-5 tg-slide-up"
                >
                  <div className="tg-flex tg-items-center tg-gap-3">
                    <Play size={24} />
                    <div className="tg-text-left">
                      <div className="tg-text-base tg-font-semibold">
                        🚀 Запустить рассылку
                      </div>
                      <div className="tg-text-sm opacity-90">
                        Начать массовую отправку сообщений
                      </div>
                    </div>
                  </div>
                </button>

                <button
                  onClick={handleNavigateToChats}
                  className="tg-button tg-button-secondary tg-button-full tg-p-5 tg-slide-up"
                >
                  <div className="tg-flex tg-items-center tg-gap-3">
                    <Users size={24} />
                    <div className="tg-text-left">
                      <div className="tg-text-base tg-font-semibold">
                        💬 Управление чатами
                      </div>
                      <div className="tg-text-sm tg-text-secondary">
                        Добавить и настроить чаты для рассылки
                      </div>
                    </div>
                  </div>
                </button>
              </>
            )}

            <button
              onClick={handleNavigateToSubscription}
              className="tg-button tg-button-ghost tg-button-full tg-p-5 tg-slide-up"
            >
              <div className="tg-flex tg-items-center tg-gap-3">
                <Settings size={24} />
                <div className="tg-text-left">
                  <div className="tg-text-base tg-font-semibold">
                    ⚙️ Управление подпиской
                  </div>
                  <div className="tg-text-sm tg-text-secondary">
                    Просмотр тарифов и продление подписки
                  </div>
                </div>
              </div>
            </button>
          </div>
        </div>

        {/* Features Card */}
        {hasActiveSubscription && (
          <div className="tg-card tg-slide-up">
            <h3 className="tg-text-lg tg-font-semibold tg-text-primary tg-mb-4">
              ✨ Доступные функции:
            </h3>
            <div className="tg-flex tg-flex-col tg-gap-3">
              <div className="tg-flex tg-items-center tg-gap-3">
                <div className="tg-badge tg-badge-success">
                  <CheckCircle size={12} />
                </div>
                <span className="tg-text-sm tg-text-primary">Безлимитная рассылка</span>
              </div>
              <div className="tg-flex tg-items-center tg-gap-3">
                <div className="tg-badge tg-badge-success">
                  <CheckCircle size={12} />
                </div>
                <span className="tg-text-sm tg-text-primary">Отправка медиафайлов</span>
              </div>
              <div className="tg-flex tg-items-center tg-gap-3">
                <div className="tg-badge tg-badge-success">
                  <CheckCircle size={12} />
                </div>
                <span className="tg-text-sm tg-text-primary">Добавление своих чатов</span>
              </div>
              <div className="tg-flex tg-items-center tg-gap-3">
                <div className="tg-badge tg-badge-success">
                  <CheckCircle size={12} />
                </div>
                <span className="tg-text-sm tg-text-primary">Настройка интервалов</span>
              </div>
            </div>
          </div>
        )}

        {/* Statistics or Upgrade Prompt */}
        {!hasActiveSubscription && (
          <div className="tg-card tg-card-gradient tg-slide-up">
            <div className="tg-text-center">
              <TrendingUp className="tg-text-accent tg-mx-auto tg-mb-3" size={48} />
              <h3 className="tg-text-lg tg-font-semibold tg-text-primary tg-mb-2">
                🎯 Увеличьте эффективность рассылки
              </h3>
              <p className="tg-text-sm tg-text-secondary tg-mb-4">
                Активируйте подписку и получите доступ к продвинутым функциям автоматизации
              </p>
              <button
                onClick={handleNavigateToSubscription}
                className="tg-button tg-button-primary tg-button-sm"
              >
                Узнать больше
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default NewHomePage;