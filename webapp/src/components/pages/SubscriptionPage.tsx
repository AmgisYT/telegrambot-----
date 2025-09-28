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
  Zap
} from 'lucide-react';

const SubscriptionPage: React.FC = () => {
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

    hapticFeedback('light');
    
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
      'Подать заявку на бесплатный пробный период? Заявка будет рассмотрена администратором.'
    );
    
    if (!confirmed) return;

    try {
      const result = await api.createTrialRequest(telegramUser.id);
      
      if (result.success) {
        hapticFeedback('success');
        showAlert('Заявка подана! Ожидайте рассмотрения администратором.');
        // Refresh user data
        const userData = await api.getUser(telegramUser.id);
        setUser(userData);
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Trial request failed:', error);
      showAlert('Ошибка отправки заявки');
    }
  };

  const getPlanIcon = (planName: string) => {
    switch (planName.toLowerCase()) {
      case '14 дней':
        return <Zap className="text-yellow-500" size={24} />;
      case 'месяц':
        return <Clock className="text-blue-500" size={24} />;
      case '6 месяцев':
        return <Star className="text-purple-500" size={24} />;
      case 'год':
        return <CheckCircle className="text-green-500" size={24} />;
      case 'навсегда':
        return <Gift className="text-red-500" size={24} />;
      default:
        return <CreditCard className="text-gray-500" size={24} />;
    }
  };

  const getBestValuePlan = () => {
    if (plans.length === 0) return null;
    // Find the plan with the best price per day
    return plans.reduce((best, current) => {
      const currentValue = current.duration_days / current.price_usd;
      const bestValue = best.duration_days / best.price_usd;
      return currentValue > bestValue ? current : best;
    });
  };

  const bestValuePlan = getBestValuePlan();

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
        {/* Header */}
        <div className="text-center mb-6">
          <h1 className="text-2xl font-bold mb-2">💳 Подписки</h1>
          <p className="text-[var(--tg-hint-color)]">
            Выберите подходящий тарифный план
          </p>
        </div>

        {/* Current Subscription Status */}
        {user && (
          <div className="card mb-6">
            <h2 className="text-lg font-semibold mb-3">Текущая подписка</h2>
            
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">
                  Статус: {user.subscription_status === 'active' ? 'Активна' : 
                           user.subscription_status === 'expired' ? 'Истекла' : 'Отсутствует'}
                </p>
                {user.subscription_end && user.subscription_status === 'active' && (
                  <p className="text-sm text-[var(--tg-hint-color)]">
                    До: {new Date(user.subscription_end).toLocaleDateString('ru')}
                  </p>
                )}
              </div>
              
              <div className={`status-badge ${
                user.subscription_status === 'active' ? 'status-active' :
                user.subscription_status === 'expired' ? 'status-expired' : 'status-pending'
              }`}>
                {user.subscription_status === 'active' ? '✅ Активна' :
                 user.subscription_status === 'expired' ? '❌ Истекла' : '⏳ Нет'}
              </div>
            </div>
          </div>
        )}

        {/* Trial Request */}
        {user && !user.is_trial_used && user.subscription_status !== 'active' && (
          <div className="card mb-6 border-2 border-[var(--tg-button-color)]">
            <div className="flex items-center gap-3 mb-3">
              <Gift className="text-[var(--tg-button-color)]" size={24} />
              <h2 className="text-lg font-semibold">🎁 Бесплатный пробный период</h2>
            </div>
            
            <p className="text-[var(--tg-hint-color)] mb-4">
              Подайте заявку на бесплатный пробный доступ. 
              Заявка будет рассмотрена администратором.
            </p>
            
            <button
              onClick={handleTrialRequest}
              className="btn btn-secondary w-full"
            >
              <Gift size={16} />
              Подать заявку на пробный период
            </button>
          </div>
        )}

        {/* Subscription Plans */}
        <div className="space-y-4">
          <h2 className="text-lg font-semibold">Доступные планы</h2>
          
          {plans.map((plan) => (
            <div 
              key={plan.id} 
              className={`card relative ${plan.id === bestValuePlan?.id ? 'border-2 border-[var(--success)]' : ''}`}
            >
              {plan.id === bestValuePlan?.id && (
                <div className="absolute -top-3 left-4 bg-[var(--success)] text-[var(--success-foreground)] px-3 py-1 rounded-full text-sm font-medium">
                  🔥 Лучшее предложение
                </div>
              )}
              
              <div className="flex items-center gap-4 mb-4">
                {getPlanIcon(plan.name)}
                <div className="flex-1">
                  <h3 className="text-lg font-semibold">{plan.name}</h3>
                  <p className="text-sm text-[var(--tg-hint-color)]">
                    {plan.description}
                  </p>
                </div>
                <div className="text-right">
                  <div className="text-xl font-bold">${plan.price_usd}</div>
                  <div className="text-sm text-[var(--tg-hint-color)]">
                    {plan.duration_days} дней
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-between mb-4">
                <div className="text-sm text-[var(--tg-hint-color)]">
                  Цена за день: ${(plan.price_usd / plan.duration_days).toFixed(3)}
                </div>
                
                {plan.duration_days === 999999 && (
                  <div className="text-sm font-medium text-[var(--success)]">
                    ♾️ Навсегда
                  </div>
                )}
              </div>

              <button
                onClick={() => handlePurchase(plan)}
                disabled={purchasing === plan.id || user?.subscription_status === 'active'}
                className={`btn w-full ${
                  user?.subscription_status === 'active' 
                    ? 'btn-secondary' 
                    : plan.id === bestValuePlan?.id 
                      ? 'btn-success' 
                      : 'btn-primary'
                }`}
              >
                {purchasing === plan.id ? (
                  <>
                    <div className="loading"></div>
                    Обработка...
                  </>
                ) : user?.subscription_status === 'active' ? (
                  'У вас уже есть активная подписка'
                ) : (
                  <>
                    <CreditCard size={16} />
                    Купить за ${plan.price_usd}
                  </>
                )}
              </button>
            </div>
          ))}
        </div>

        {/* Features List */}
        <div className="card mt-6">
          <h2 className="text-lg font-semibold mb-4">Что включено в подписку:</h2>
          
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-[var(--success)]" />
              <span>Автоматическая рассылка в телеграм чаты</span>
            </div>
            
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-[var(--success)]" />
              <span>Добавление неограниченного количества чатов</span>
            </div>
            
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-[var(--success)]" />
              <span>Настройка интервалов отправки</span>
            </div>
            
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-[var(--success)]" />
              <span>Отправка фото и видео</span>
            </div>
            
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-[var(--success)]" />
              <span>Персональные настройки для каждого чата</span>
            </div>
            
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-[var(--success)]" />
              <span>Техническая поддержка</span>
            </div>
          </div>
        </div>

        {/* Payment Info */}
        <div className="card mt-6 bg-[var(--tg-bg-color)] border border-[var(--border)]">
          <div className="flex items-center gap-3 mb-2">
            <CreditCard size={20} className="text-[var(--tg-button-color)]" />
            <span className="font-medium">Способы оплаты</span>
          </div>
          
          <p className="text-sm text-[var(--tg-hint-color)]">
            Принимаем криптовалюты через Crypto Bot API: Bitcoin, Ethereum, 
            USDT, TON и другие популярные монеты.
          </p>
        </div>
      </div>
    </div>
  );
};

export default SubscriptionPage;