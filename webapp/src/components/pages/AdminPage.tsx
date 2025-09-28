import React, { useEffect, useState } from 'react';
import { useTelegram } from '../../hooks/useTelegram';
import { api } from '../../api/client';
import type { User, TrialRequest, SubscriptionPlan } from '../../types/api';
import { 
  Users, 
  UserPlus, 
  UserMinus, 
  Search, 
  Clock,
  CheckCircle,
  XCircle,
  Gift,
  CreditCard,
  Crown,
  Calendar
} from 'lucide-react';

interface AdminTab {
  id: string;
  label: string;
  icon: React.ReactNode;
  emoji: string;
}

const AdminPage: React.FC = () => {
  const { user: telegramUser, hapticFeedback, showAlert, showConfirm } = useTelegram();
  const [user, setUser] = useState<User | null>(null);
  const [activeTab, setActiveTab] = useState('users');
  const [users, setUsers] = useState<User[]>([]);
  const [trialRequests, setTrialRequests] = useState<TrialRequest[]>([]);
  const [subscriptionPlans, setSubscriptionPlans] = useState<SubscriptionPlan[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState<number | null>(null);

  const adminTabs: AdminTab[] = [
    {
      id: 'users',
      label: 'Пользователи',
      icon: <Users size={20} />,
      emoji: '👥'
    },
    {
      id: 'trials',
      label: 'Заявки',
      icon: <Clock size={20} />,
      emoji: '📋'
    },
    {
      id: 'grant',
      label: 'Выдать',
      icon: <Gift size={20} />,
      emoji: '🎁'
    }
  ];

  useEffect(() => {
    const loadData = async () => {
      if (!telegramUser) return;

      try {
        const [userData, usersData, trialsData, plansData] = await Promise.all([
          api.getUser(telegramUser.id),
          api.getAllUsers(),
          api.getTrialRequests(),
          api.getSubscriptionPlans()
        ]);
        
        setUser(userData);
        setUsers(usersData);
        setTrialRequests(trialsData.filter(req => req.status === 'pending'));
        setSubscriptionPlans(plansData.filter(plan => plan.name !== 'Пробный период'));
      } catch (error) {
        console.error('Failed to load admin data:', error);
        showAlert('Ошибка загрузки административных данных');
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [telegramUser, showAlert]);

  const handleApproveTrialRequest = async (request: TrialRequest) => {
    hapticFeedback('medium');
    
    const confirmed = await showConfirm(
      `Одобрить заявку на пробный период от пользователя ${request.username || request.user_id}?`
    );
    
    if (!confirmed) return;

    setProcessing(request.id);

    try {
      const result = await api.performAdminAction({
        action: 'approve_trial',
        target_user_id: request.user_id,
        trial_request_id: request.id
      });

      if (result.success) {
        hapticFeedback('success');
        showAlert('Заявка одобрена!');
        
        // Remove from pending requests
        setTrialRequests(prev => prev.filter(req => req.id !== request.id));
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to approve trial:', error);
      showAlert('Ошибка одобрения заявки');
    } finally {
      setProcessing(null);
    }
  };

  const handleRejectTrialRequest = async (request: TrialRequest) => {
    hapticFeedback('medium');
    
    const confirmed = await showConfirm(
      `Отклонить заявку на пробный период от пользователя ${request.username || request.user_id}?`
    );
    
    if (!confirmed) return;

    setProcessing(request.id);

    try {
      const result = await api.performAdminAction({
        action: 'reject_trial',
        target_user_id: request.user_id,
        trial_request_id: request.id
      });

      if (result.success) {
        hapticFeedback('success');
        showAlert('Заявка отклонена');
        
        // Remove from pending requests
        setTrialRequests(prev => prev.filter(req => req.id !== request.id));
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to reject trial:', error);
      showAlert('Ошибка отклонения заявки');
    } finally {
      setProcessing(null);
    }
  };

  const handleGrantSubscription = async (userId: number, planId: number) => {
    hapticFeedback('medium');
    
    const plan = subscriptionPlans.find(p => p.id === planId);
    const targetUser = users.find(u => u.user_id === userId);
    
    const confirmed = await showConfirm(
      `Выдать подписку "${plan?.name}" пользователю ${targetUser?.username || targetUser?.first_name || userId}?`
    );
    
    if (!confirmed) return;

    setProcessing(userId);

    try {
      const result = await api.performAdminAction({
        action: 'grant_subscription',
        target_user_id: userId,
        plan_id: planId
      });

      if (result.success) {
        hapticFeedback('success');
        showAlert('Подписка выдана!');
        
        // Refresh users data
        const updatedUsers = await api.getAllUsers();
        setUsers(updatedUsers);
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to grant subscription:', error);
      showAlert('Ошибка выдачи подписки');
    } finally {
      setProcessing(null);
    }
  };

  const handleRevokeSubscription = async (userId: number) => {
    hapticFeedback('medium');
    
    const targetUser = users.find(u => u.user_id === userId);
    
    const confirmed = await showConfirm(
      `Отозвать подписку у пользователя ${targetUser?.username || targetUser?.first_name || userId}?`
    );
    
    if (!confirmed) return;

    setProcessing(userId);

    try {
      const result = await api.performAdminAction({
        action: 'revoke_subscription',
        target_user_id: userId
      });

      if (result.success) {
        hapticFeedback('success');
        showAlert('Подписка отозвана');
        
        // Refresh users data
        const updatedUsers = await api.getAllUsers();
        setUsers(updatedUsers);
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to revoke subscription:', error);
      showAlert('Ошибка отзыва подписки');
    } finally {
      setProcessing(null);
    }
  };

  const filteredUsers = users.filter(user =>
    user.username?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    user.first_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    user.user_id.toString().includes(searchQuery)
  );

  if (loading) {
    return (
      <div className="container py-6">
        <div className="flex items-center justify-center min-h-[50vh]">
          <div className="loading"></div>
        </div>
      </div>
    );
  }

  // Check admin access
  if (!user?.is_admin) {
    return (
      <div className="container py-6">
        <div className="text-center">
          <div className="text-4xl mb-4">❌</div>
          <h1 className="text-xl font-bold mb-2">Доступ запрещен</h1>
          <p className="text-[var(--tg-hint-color)]">
            У вас нет прав администратора
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="container py-6">
      <div className="fade-in">
        {/* Header */}
        <div className="text-center mb-6">
          <h1 className="text-2xl font-bold mb-2">👑 Админ панель</h1>
          <p className="text-[var(--tg-hint-color)]">
            Управление пользователями и подписками
          </p>
        </div>

        {/* Navigation Tabs */}
        <div className="nav-tabs mb-6">
          {adminTabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                hapticFeedback('light');
              }}
              className={`nav-tab ${activeTab === tab.id ? 'active' : ''}`}
            >
              <div className="flex items-center gap-2">
                <span>{tab.emoji}</span>
                <span className="hidden sm:inline">{tab.label}</span>
              </div>
            </button>
          ))}
        </div>

        {/* Users Tab */}
        {activeTab === 'users' && (
          <div className="space-y-4">
            {/* Search */}
            <div className="card">
              <div className="relative">
                <Search size={20} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-[var(--tg-hint-color)]" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Поиск по username, имени или ID..."
                  className="input pl-10"
                />
              </div>
            </div>

            {/* Users List */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Пользователи ({filteredUsers.length})</h2>
              </div>

              {filteredUsers.map((user) => (
                <div key={user.user_id} className="card">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 bg-[var(--tg-button-color)] rounded-full flex items-center justify-center text-white font-medium">
                      {user.first_name?.[0] || 'U'}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium truncate">
                          {user.first_name} {user.last_name}
                        </span>
                        {user.is_admin && (
                          <Crown size={16} className="text-yellow-500" />
                        )}
                      </div>
                      
                      <div className="text-sm text-[var(--tg-hint-color)]">
                        @{user.username || 'без_username'} • ID: {user.user_id}
                      </div>
                      
                      <div className="flex items-center gap-4 mt-1">
                        <span className={`status-badge ${
                          user.subscription_status === 'active' ? 'status-active' :
                          user.subscription_status === 'expired' ? 'status-expired' : 'status-pending'
                        }`}>
                          {user.subscription_status === 'active' ? 'Активна' :
                           user.subscription_status === 'expired' ? 'Истекла' : 'Нет подписки'}
                        </span>
                        
                        {user.subscription_end && user.subscription_status === 'active' && (
                          <span className="text-xs text-[var(--tg-hint-color)]">
                            До: {new Date(user.subscription_end).toLocaleDateString('ru')}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="flex gap-2">
                      {user.subscription_status === 'active' ? (
                        <button
                          onClick={() => handleRevokeSubscription(user.user_id)}
                          disabled={processing === user.user_id}
                          className="btn btn-destructive p-2"
                          title="Отозвать подписку"
                        >
                          {processing === user.user_id ? (
                            <div className="loading w-4 h-4"></div>
                          ) : (
                            <UserMinus size={16} />
                          )}
                        </button>
                      ) : (
                        <select
                          onChange={(e) => {
                            const planId = Number(e.target.value);
                            if (planId) {
                              handleGrantSubscription(user.user_id, planId);
                              e.target.value = '';
                            }
                          }}
                          disabled={processing === user.user_id}
                          className="text-sm p-1 border rounded"
                        >
                          <option value="">Выдать подписку</option>
                          {subscriptionPlans.map(plan => (
                            <option key={plan.id} value={plan.id}>
                              {plan.name} (${plan.price_usd})
                            </option>
                          ))}
                        </select>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Trial Requests Tab */}
        {activeTab === 'trials' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Заявки на пробный период ({trialRequests.length})</h2>
            </div>

            {trialRequests.length > 0 ? (
              <div className="space-y-3">
                {trialRequests.map((request) => (
                  <div key={request.id} className="card">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 bg-orange-500 rounded-full flex items-center justify-center text-white">
                        <Clock size={20} />
                      </div>

                      <div className="flex-1">
                        <div className="font-medium">
                          {request.username ? `@${request.username}` : `ID: ${request.user_id}`}
                        </div>
                        
                        <div className="text-sm text-[var(--tg-hint-color)]">
                          Подана: {new Date(request.request_date).toLocaleString('ru')}
                        </div>
                        
                        <span className="status-badge status-pending">
                          ⏳ Ожидает рассмотрения
                        </span>
                      </div>

                      <div className="flex gap-2">
                        <button
                          onClick={() => handleApproveTrialRequest(request)}
                          disabled={processing === request.id}
                          className="btn btn-success p-2"
                          title="Одобрить"
                        >
                          {processing === request.id ? (
                            <div className="loading w-4 h-4"></div>
                          ) : (
                            <CheckCircle size={16} />
                          )}
                        </button>
                        
                        <button
                          onClick={() => handleRejectTrialRequest(request)}
                          disabled={processing === request.id}
                          className="btn btn-destructive p-2"
                          title="Отклонить"
                        >
                          <XCircle size={16} />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="card text-center py-8">
                <Clock size={48} className="text-[var(--tg-hint-color)] mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">Нет новых заявок</h3>
                <p className="text-[var(--tg-hint-color)]">
                  Все заявки на пробный период обработаны
                </p>
              </div>
            )}
          </div>
        )}

        {/* Grant Subscription Tab */}
        {activeTab === 'grant' && (
          <div className="space-y-4">
            <div className="card">
              <h2 className="text-lg font-semibold mb-4">🎁 Быстрая выдача подписки</h2>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">
                    Поиск пользователя
                  </label>
                  <div className="relative">
                    <Search size={20} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-[var(--tg-hint-color)]" />
                    <input
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Введите @username, имя или ID пользователя"
                      className="input pl-10"
                    />
                  </div>
                </div>

                {searchQuery && filteredUsers.length > 0 && (
                  <div className="space-y-2">
                    <label className="block text-sm font-medium">
                      Найденные пользователи:
                    </label>
                    {filteredUsers.slice(0, 5).map((user) => (
                      <div key={user.user_id} className="flex items-center justify-between p-3 bg-[var(--tg-bg-color)] rounded border">
                        <div>
                          <div className="font-medium">
                            {user.first_name} {user.last_name}
                          </div>
                          <div className="text-sm text-[var(--tg-hint-color)]">
                            @{user.username || 'без_username'} • ID: {user.user_id}
                          </div>
                        </div>
                        
                        <select
                          onChange={(e) => {
                            const planId = Number(e.target.value);
                            if (planId) {
                              handleGrantSubscription(user.user_id, planId);
                              e.target.value = '';
                            }
                          }}
                          className="text-sm p-2 border rounded"
                        >
                          <option value="">Выбрать план</option>
                          {subscriptionPlans.map(plan => (
                            <option key={plan.id} value={plan.id}>
                              {plan.name} (${plan.price_usd})
                            </option>
                          ))}
                        </select>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Available Plans */}
            <div className="card">
              <h3 className="font-semibold mb-3">📋 Доступные планы подписок</h3>
              
              <div className="space-y-2">
                {subscriptionPlans.map((plan) => (
                  <div key={plan.id} className="flex items-center justify-between p-3 bg-[var(--tg-bg-color)] rounded border">
                    <div>
                      <div className="font-medium">{plan.name}</div>
                      <div className="text-sm text-[var(--tg-hint-color)]">
                        {plan.duration_days} дней • ${plan.price_usd}
                      </div>
                    </div>
                    <CreditCard size={16} className="text-[var(--tg-button-color)]" />
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AdminPage;