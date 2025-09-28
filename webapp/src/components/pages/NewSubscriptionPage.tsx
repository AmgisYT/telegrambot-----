import React, { useEffect, useState } from 'react';
import { useTelegram } from '../../hooks/useTelegram';
import { api } from '../../api/client';
import type { SubscriptionPlan, User } from '../../types/api';
import { 
  CreditCard, 
  Clock, 
  CheckCircle, 
  Gift, 
  Star,
  Zap,
  Crown,
  Sparkles,
  Shield,
  Rocket,
  Award,
  Infinity
} from 'lucide-react';
import { clsx } from 'clsx';

const NewSubscriptionPage: React.FC = () => {
  const { user: telegramUser, hapticFeedback, showAlert, showConfirm } = useTelegram();
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [purchasing, setPurchasing] = useState<number | null>(null);

  useEffect(() => {
    const loadData = async () => {
      if (!telegramUser) return;

      try {
        const [plansData, userData] = await Promise.all([
          api.getSubscriptionPlans(),
          api.getUser(telegramUser.id)
        ]);
        
        setPlans(plansData.filter(plan => plan.name !== 'Пробный период'));
        setUser(userData);
      } catch (error) {
        console.error('Failed to load subscription data:', error);
        showAlert('Ошибка загрузки данных подписки');
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [telegramUser, showAlert]);

  const handlePurchase = async (plan: SubscriptionPlan) => {
    if (!telegramUser) return;

    hapticFeedback('medium');
    
    const confirmed = await showConfirm(
      `Купить подписку "${plan.name}" за $${plan.price_usd}?`
    );
    
    if (!confirmed) return;

    setPurchasing(plan.id);
    
    try {
      const payment = await api.createPayment({
        plan_id: plan.id,
        user_id: telegramUser.id
      });
      
      // Open payment URL in Telegram
      if (window.Telegram?.WebApp) {
        window.Telegram.WebApp.openLink(payment.payment_url);
      } else {
        window.open(payment.payment_url, '_blank');
      }
      
      showAlert('Переходим к оплате...');
    } catch (error) {
      console.error('Payment creation failed:', error);
      showAlert('Ошибка создания платежа');
    } finally {
      setPurchasing(null);
    }
  };

  const handleTrialRequest = async () => {
    if (!telegramUser) return;

    hapticFeedback('light');
    
    const confirmed = await showConfirm(
      'Подать заявку на пробный период? Заявка будет рассмотрена администратором.'
    );
    
    if (!confirmed) return;

    showAlert('Эта функция временно недоступна. Обратитесь к администратору.');
  };

  const getPlanIcon = (planName: string) => {
    if (planName.toLowerCase().includes('премиум') || planName.toLowerCase().includes('premium')) {
      return <Crown className="tg-text-warning" size={24} />;
    }
    if (planName.toLowerCase().includes('базовый') || planName.toLowerCase().includes('basic')) {
      return <Shield className="tg-text-info" size={24} />;
    }
    if (planName.toLowerCase().includes('про') || planName.toLowerCase().includes('pro')) {
      return <Rocket className="tg-text-accent" size={24} />;
    }
    return <Star className="tg-text-success" size={24} />;
  };

  const getPlanGradient = (planName: string) => {
    if (planName.toLowerCase().includes('премиум') || planName.toLowerCase().includes('premium')) {
      return 'tg-card-warning';
    }
    if (planName.toLowerCase().includes('про') || planName.toLowerCase().includes('pro')) {
      return 'tg-card-success';
    }
    return 'tg-card-gradient';
  };

  if (loading) {
    return (
      <div className="tg-loading-page">
        <div className="tg-loading tg-loading-lg"></div>
        <span className="tg-text-sm tg-text-secondary">Загрузка планов...</span>
      </div>
    );
  }

  const hasActiveSubscription = user?.subscription_status === 'active';

  return (
    <div className="tg-min-h-screen tg-fade-in">
      <div className="tg-container tg-py-6">
        {/* Header */}
        <div className="tg-mb-6">
          <h1 className="tg-text-2xl tg-font-bold tg-text-primary tg-mb-2">
            💎 Подписка
          </h1>
          <p className="tg-text-base tg-text-secondary">
            Выберите подходящий тарифный план для полного доступа
          </p>
        </div>

        {/* Current Subscription Status */}
        {hasActiveSubscription ? (
          <div className="tg-card tg-card-success tg-mb-6 tg-scale-in">
            <div className="tg-flex tg-items-center tg-gap-4 tg-mb-4">
              <div className="tg-p-3 tg-rounded-lg tg-text-success">
                <Sparkles size={32} />
              </div>
              <div className="tg-flex-1">
                <h3 className="tg-text-xl tg-font-bold tg-text-success tg-mb-1">
                  ✨ Подписка активна
                </h3>
                <p className="tg-text-sm tg-text-secondary">
                  {user?.subscription_end && 
                    `Действует до ${new Date(user.subscription_end).toLocaleDateString('ru-RU')}`
                  }
                </p>
              </div>
            </div>
            <div className="tg-p-4 tg-rounded-lg" style={{backgroundColor: 'rgba(34, 197, 94, 0.1)'}}>
              <div className="tg-flex tg-items-center tg-gap-2">
                <CheckCircle className="tg-text-success" size={16} />
                <span className="tg-text-sm tg-text-success tg-font-medium">
                  Полный доступ ко всем функциям рассылки
                </span>
              </div>
            </div>
          </div>
        ) : (
          <div className="tg-card tg-mb-6 tg-scale-in">
            <div className="tg-flex tg-items-center tg-gap-4 tg-mb-4">
              <div className="tg-p-3 tg-rounded-lg tg-text-secondary">
                <Clock size={32} />
              </div>
              <div className="tg-flex-1">
                <h3 className="tg-text-xl tg-font-bold tg-text-primary tg-mb-1">
                  ⏰ Подписка неактивна
                </h3>
                <p className="tg-text-sm tg-text-secondary">
                  Выберите тарифный план для активации функций
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Trial Request */}
        {!hasActiveSubscription && !user?.is_trial_used && (
          <div className="tg-card tg-card-info tg-mb-6 tg-slide-up">
            <div className="tg-flex tg-items-center tg-gap-4 tg-mb-4">
              <div className="tg-p-3 tg-rounded-lg tg-text-info">
                <Gift size={24} />
              </div>
              <div className="tg-flex-1">
                <h3 className="tg-text-lg tg-font-semibold tg-text-info tg-mb-1">
                  🎁 Пробный период
                </h3>
                <p className="tg-text-sm tg-text-secondary">
                  Подайте заявку на бесплатный пробный период
                </p>
              </div>
            </div>
            <button
              onClick={handleTrialRequest}
              className="tg-button tg-button-primary tg-button-full"
            >
              <Gift size={16} />
              Подать заявку на пробный период
            </button>
          </div>
        )}

        {/* Subscription Plans */}
        <div className="tg-mb-6">
          <h2 className="tg-text-xl tg-font-semibold tg-text-primary tg-mb-4">
            🚀 Тарифные планы
          </h2>
          
          <div className="tg-flex tg-flex-col tg-gap-4">
            {plans.map((plan, index) => (
              <div
                key={plan.id}
                className={clsx(
                  'tg-card tg-card-hover tg-transition tg-slide-up',
                  getPlanGradient(plan.name)
                )}
                style={{ animationDelay: `${index * 0.1}s` }}
              >
                <div className="tg-flex tg-items-start tg-justify-between tg-mb-4">
                  <div className="tg-flex-1">
                    <div className="tg-flex tg-items-center tg-gap-3 tg-mb-2">
                      {getPlanIcon(plan.name)}
                      <h3 className="tg-text-lg tg-font-bold tg-text-primary">
                        {plan.name}
                      </h3>
                      {plan.name.toLowerCase().includes('премиум') && (
                        <div className="tg-badge tg-badge-warning">
                          <Crown size={12} />
                          ПОПУЛЯРНЫЙ
                        </div>
                      )}
                    </div>
                    <p className="tg-text-sm tg-text-secondary tg-mb-3">
                      {plan.description}
                    </p>
                    
                    <div className="tg-flex tg-items-center tg-gap-2 tg-mb-3">
                      <Clock className="tg-text-accent" size={16} />
                      <span className="tg-text-sm tg-text-primary tg-font-medium">
                        {plan.duration_days} дней
                      </span>
                    </div>
                  </div>
                  
                  <div className="tg-text-right">
                    <div className="tg-text-2xl tg-font-bold tg-text-primary tg-mb-1">
                      ${plan.price_usd}
                    </div>
                    <div className="tg-text-sm tg-text-secondary">
                      ${(plan.price_usd / plan.duration_days).toFixed(2)}/день
                    </div>
                  </div>
                </div>

                {/* Features */}
                <div className="tg-p-4 tg-mb-4 tg-rounded-lg" style={{backgroundColor: 'rgba(255, 255, 255, 0.03)'}}>
                  <div className="tg-flex tg-flex-col tg-gap-2">
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <CheckCircle className="tg-text-success" size={16} />
                      <span className="tg-text-sm tg-text-primary">
                        <Infinity size={16} className="inline tg-mr-1" />
                        Безлимитная рассылка
                      </span>
                    </div>
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <CheckCircle className="tg-text-success" size={16} />
                      <span className="tg-text-sm tg-text-primary">
                        📁 Отправка медиафайлов
                      </span>
                    </div>
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <CheckCircle className="tg-text-success" size={16} />
                      <span className="tg-text-sm tg-text-primary">
                        💬 Добавление своих чатов
                      </span>
                    </div>
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <CheckCircle className="tg-text-success" size={16} />
                      <span className="tg-text-sm tg-text-primary">
                        🛠 Техническая поддержка 24/7
                      </span>
                    </div>
                  </div>
                </div>

                <button
                  onClick={() => handlePurchase(plan)}
                  disabled={purchasing === plan.id || hasActiveSubscription}
                  className={clsx(
                    'tg-button tg-button-full tg-transition',
                    hasActiveSubscription
                      ? 'tg-button-ghost'
                      : purchasing === plan.id
                      ? 'tg-button-secondary'
                      : plan.name.toLowerCase().includes('премиум')
                      ? 'tg-button-warning'
                      : 'tg-button-primary'
                  )}
                >
                  {purchasing === plan.id ? (
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <div className="tg-loading tg-loading-sm"></div>
                      <span>Обработка...</span>
                    </div>
                  ) : hasActiveSubscription ? (
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <CheckCircle size={16} />
                      <span>Подписка активна</span>
                    </div>
                  ) : (
                    <div className="tg-flex tg-items-center tg-gap-2">
                      <CreditCard size={16} />
                      <span>Купить подписку за ${plan.price_usd}</span>
                    </div>
                  )}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Payment Info */}
        <div className="tg-card tg-card-elevated tg-slide-up">
          <div className="tg-flex tg-items-center tg-gap-3 tg-mb-3">
            <div className="tg-p-2 tg-rounded-lg tg-text-warning">
              <Zap size={20} />
            </div>
            <h3 className="tg-text-lg tg-font-semibold tg-text-primary">
              ⚡ Мгновенная активация
            </h3>
          </div>
          <p className="tg-text-sm tg-text-secondary tg-mb-3">
            Подписка активируется автоматически после успешной оплаты через Crypto Bot.
          </p>
          <div className="tg-flex tg-flex-col tg-gap-2">
            <div className="tg-flex tg-items-center tg-gap-2">
              <Award className="tg-text-success" size={16} />
              <span className="tg-text-sm tg-text-primary">Поддержка всех популярных криптовалют</span>
            </div>
            <div className="tg-flex tg-items-center tg-gap-2">
              <Shield className="tg-text-success" size={16} />
              <span className="tg-text-sm tg-text-primary">Безопасные платежи через Telegram</span>
            </div>
            <div className="tg-flex tg-items-center tg-gap-2">
              <CreditCard className="tg-text-success" size={16} />
              <span className="tg-text-sm tg-text-primary">Поддержка банковских карт</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NewSubscriptionPage;