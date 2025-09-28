import React, { useEffect, useState } from 'react';
import { useTelegram } from '../../hooks/useTelegram';
import { api } from '../../api/client';
import type { User, UserSelectedChat, Channel } from '../../types/api';
import { 
  Plus, 
  MessageSquare, 
  CheckCircle, 
  Circle, 
  ExternalLink,
  Search,
  Trash2,
  Users,
  Hash,
  Link,
  Globe,
  Activity,
  TrendingUp,
  Settings,
  AlertCircle,
  HelpCircle,
  ArrowRight
} from 'lucide-react';
import { clsx } from 'clsx';

const ChatsPage: React.FC = () => {
  const { user: telegramUser, hapticFeedback, showAlert, showConfirm } = useTelegram();
  const [user, setUser] = useState<User | null>(null);
  const [userChats, setUserChats] = useState<UserSelectedChat[]>([]);
  const [allChats, setAllChats] = useState<Channel[]>([]);
  const [newChatLink, setNewChatLink] = useState('');
  const [loading, setLoading] = useState(true);
  const [adding, setAdding] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    const loadData = async () => {
      if (!telegramUser) return;

      try {
        const [userData, userChatsData, allChatsData] = await Promise.all([
          api.getUser(telegramUser.id),
          api.getUserSelectedChats(telegramUser.id),
          api.getChannels()
        ]);
        
        setUser(userData);
        setUserChats(userChatsData);
        setAllChats(allChatsData);
      } catch (error) {
        console.error('Failed to load chats data:', error);
        showAlert('Ошибка загрузки данных чатов');
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [telegramUser, showAlert]);

  const handleAddChat = async () => {
    if (!telegramUser || !newChatLink.trim()) {
      showAlert('Введите ссылку на чат или username');
      return;
    }

    hapticFeedback('light');
    setAdding(true);

    try {
      const result = await api.addUserChat({
        user_id: telegramUser.id,
        chat_link: newChatLink.trim()
      });

      if (result.success) {
        hapticFeedback('success');
        showAlert('Чат успешно добавлен!');
        setNewChatLink('');
        
        // Refresh user chats
        const updatedChats = await api.getUserSelectedChats(telegramUser.id);
        setUserChats(updatedChats);
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to add chat:', error);
      showAlert('Ошибка добавления чата');
    } finally {
      setAdding(false);
    }
  };

  const handleToggleChat = async (chatId: string, isSelected: boolean) => {
    if (!telegramUser) return;

    hapticFeedback('light');

    try {
      const result = await api.toggleChatSelection(telegramUser.id, chatId, isSelected);

      if (result.success) {
        // Update local state
        setUserChats(prev => 
          prev.map(chat => 
            chat.channel_id === chatId 
              ? { ...chat, is_selected: isSelected }
              : chat
          )
        );
      } else {
        showAlert('Ошибка изменения статуса чата');
      }
    } catch (error) {
      console.error('Failed to toggle chat:', error);
      showAlert('Ошибка изменения статуса чата');
    }
  };

  const validateChatLink = (link: string): boolean => {
    // Check for Telegram chat link patterns
    const telegramPatterns = [
      /^https:\/\/t\.me\/\w+$/,           // t.me/username
      /^@\w+$/,                          // @username
      /^\w+$/,                           // username
      /^https:\/\/t\.me\/joinchat\/\w+$/, // t.me/joinchat/hash
      /^https:\/\/t\.me\/\+\w+$/         // t.me/+hash
    ];

    return telegramPatterns.some(pattern => pattern.test(link.trim()));
  };

  const formatChatId = (chatId: string): string => {
    if (chatId.startsWith('@')) return chatId;
    if (chatId.includes('t.me/')) {
      const parts = chatId.split('/');
      return '@' + parts[parts.length - 1];
    }
    return '@' + chatId;
  };

  const getChatLinkIcon = (chatId: string) => {
    if (chatId.includes('joinchat/') || chatId.includes('+')) {
      return <Hash className="tg-text-accent" size={16} />;
    }
    if (chatId.includes('t.me/')) {
      return <Link className="tg-text-info" size={16} />;
    }
    return <MessageSquare className="tg-text-primary" size={16} />;
  };

  const filteredChats = userChats.filter(chat =>
    chat.channel_id.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const selectedChatsCount = userChats.filter(chat => chat.is_selected).length;

  if (loading) {
    return (
      <div className="tg-loading-page">
        <div className="tg-loading tg-loading-lg"></div>
        <span className="tg-text-sm tg-text-secondary">Загрузка чатов...</span>
      </div>
    );
  }

  // Check subscription
  if (user?.subscription_status !== 'active') {
    return (
      <div className="tg-min-h-screen tg-fade-in">
        <div className="tg-container tg-py-6">
          <div className="tg-card tg-text-center tg-slide-up">
            <div className="tg-p-6">
              <div className="tg-text-6xl tg-mb-4">🔒</div>
              <h1 className="tg-text-xl tg-font-bold tg-text-primary tg-mb-2">
                Требуется подписка
              </h1>
              <p className="tg-text-sm tg-text-secondary tg-mb-6">
                Для управления чатами необходимо оформить подписку
              </p>
              <button 
                onClick={() => window.location.href = '/subscription'}
                className="tg-button tg-button-primary"
              >
                💎 Оформить подписку
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="tg-min-h-screen tg-fade-in">
      <div className="tg-container tg-py-6">
        {/* Header */}
        <div className="tg-mb-6">
          <h1 className="tg-text-2xl tg-font-bold tg-text-primary tg-mb-2">
            💬 Мои чаты
          </h1>
          <p className="tg-text-base tg-text-secondary">
            Управление чатами для рассылки сообщений
          </p>
        </div>

        {/* Stats */}
        <div className="tg-grid tg-grid-cols-3 tg-gap-4 tg-mb-6">
          <div className="tg-card tg-text-center tg-py-4 tg-scale-in">
            <div className="tg-p-2 tg-rounded-lg tg-text-primary tg-mx-auto tg-mb-2 tg-w-fit">
              <Users size={20} />
            </div>
            <div className="tg-text-lg tg-font-bold tg-text-primary">{userChats.length}</div>
            <div className="tg-text-sm tg-text-secondary">Всего чатов</div>
          </div>
          
          <div className="tg-card tg-text-center tg-py-4 tg-scale-in">
            <div className="tg-p-2 tg-rounded-lg tg-text-success tg-mx-auto tg-mb-2 tg-w-fit">
              <CheckCircle size={20} />
            </div>
            <div className="tg-text-lg tg-font-bold tg-text-success">{selectedChatsCount}</div>
            <div className="tg-text-sm tg-text-secondary">Активных</div>
          </div>
          
          <div className="tg-card tg-text-center tg-py-4 tg-scale-in">
            <div className="tg-p-2 tg-rounded-lg tg-text-info tg-mx-auto tg-mb-2 tg-w-fit">
              <Activity size={20} />
            </div>
            <div className="tg-text-lg tg-font-bold tg-text-info">{userChats.length - selectedChatsCount}</div>
            <div className="tg-text-sm tg-text-secondary">Неактивных</div>
          </div>
        </div>

        {/* Add New Chat */}
        <div className="tg-card tg-mb-6 tg-slide-up">
          <div className="tg-flex tg-items-center tg-gap-3 tg-mb-4">
            <div className="tg-p-2 tg-rounded-lg tg-text-primary">
              <Plus size={20} />
            </div>
            <h2 className="tg-text-lg tg-font-semibold tg-text-primary">
              ➕ Добавить новый чат
            </h2>
          </div>
          
          <div className="tg-flex tg-flex-col tg-gap-4">
            <div>
              <input
                type="text"
                value={newChatLink}
                onChange={(e) => setNewChatLink(e.target.value)}
                placeholder="@username, t.me/username или ссылка"
                className={clsx(
                  'tg-input',
                  newChatLink && !validateChatLink(newChatLink) && 'tg-border-destructive'
                )}
              />
              
              {newChatLink && !validateChatLink(newChatLink) && (
                <div className="tg-flex tg-items-center tg-gap-2 tg-mt-2 tg-p-2 tg-rounded-lg tg-bg-red-100 tg-text-destructive">
                  <AlertCircle size={16} />
                  <span className="tg-text-sm">Неверный формат ссылки или username</span>
                </div>
              )}
              
              <div className="tg-mt-3 tg-p-3 tg-rounded-lg" style={{backgroundColor: 'rgba(255, 255, 255, 0.03)'}}>
                <div className="tg-text-sm tg-text-secondary tg-mb-2">
                  📝 Поддерживаемые форматы:
                </div>
                <div className="tg-flex tg-flex-col tg-gap-1 tg-text-sm">
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Hash size={12} className="tg-text-accent" />
                    <span className="tg-text-primary">@username</span>
                  </div>
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Link size={12} className="tg-text-info" />
                    <span className="tg-text-primary">https://t.me/username</span>
                  </div>
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Globe size={12} className="tg-text-warning" />
                    <span className="tg-text-primary">https://t.me/joinchat/hash</span>
                  </div>
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Plus size={12} className="tg-text-success" />
                    <span className="tg-text-primary">https://t.me/+hash</span>
                  </div>
                </div>
              </div>
            </div>

            <button
              onClick={handleAddChat}
              disabled={adding || !newChatLink.trim() || !validateChatLink(newChatLink)}
              className={clsx(
                'tg-button tg-button-full',
                (!newChatLink.trim() || !validateChatLink(newChatLink))
                  ? 'tg-button-ghost'
                  : 'tg-button-primary'
              )}
            >
              {adding ? (
                <div className="tg-flex tg-items-center tg-gap-2">
                  <div className="tg-loading tg-loading-sm"></div>
                  Добавление...
                </div>
              ) : (
                <div className="tg-flex tg-items-center tg-gap-2">
                  <Plus size={16} />
                  Добавить чат
                </div>
              )}
            </button>
          </div>
        </div>

        {/* Search */}
        {userChats.length > 0 && (
          <div className="tg-card tg-mb-4 tg-slide-up">
            <div className="tg-relative">
              <Search size={20} className="tg-absolute tg-left-3 tg-top-1/2 tg-transform -tg-translate-y-1/2 tg-text-secondary" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Поиск по чатам..."
                className="tg-input tg-pl-10"
              />
            </div>
          </div>
        )}

        {/* Chats List */}
        <div className="tg-flex tg-flex-col tg-gap-4">
          {filteredChats.length > 0 ? (
            <>
              <div className="tg-flex tg-items-center tg-justify-between">
                <h2 className="tg-text-lg tg-font-semibold tg-text-primary">
                  📋 Ваши чаты
                </h2>
                {selectedChatsCount > 0 && (
                  <div className="tg-badge tg-badge-success">
                    ✓ {selectedChatsCount} активных
                  </div>
                )}
              </div>

              {filteredChats.map((chat, index) => (
                <div 
                  key={chat.id} 
                  className="tg-card tg-card-hover tg-transition tg-slide-up"
                  style={{ animationDelay: `${index * 0.05}s` }}
                >
                  <div className="tg-flex tg-items-center tg-gap-4">
                    <button
                      onClick={() => handleToggleChat(chat.channel_id, !chat.is_selected)}
                      className="tg-flex-shrink-0 tg-transition"
                    >
                      {chat.is_selected ? (
                        <CheckCircle size={24} className="tg-text-success" />
                      ) : (
                        <Circle size={24} className="tg-text-secondary" />
                      )}
                    </button>

                    <div className="tg-flex-1 tg-min-w-0">
                      <div className="tg-flex tg-items-center tg-gap-2 tg-mb-1">
                        {getChatLinkIcon(chat.channel_id)}
                        <span className="tg-font-medium tg-text-primary tg-truncate">
                          {formatChatId(chat.channel_id)}
                        </span>
                        {chat.is_selected && (
                          <div className="tg-badge tg-badge-success tg-badge-sm">
                            Активный
                          </div>
                        )}
                      </div>
                      
                      <div className="tg-text-sm tg-text-secondary">
                        Добавлен: {new Date(chat.created_date).toLocaleDateString('ru-RU')}
                      </div>
                    </div>

                    <div className="tg-flex tg-gap-2">
                      {/* Open link button */}
                      {(chat.channel_id.includes('t.me') || chat.channel_id.startsWith('@')) && (
                        <button
                          onClick={() => {
                            const url = chat.channel_id.startsWith('@') 
                              ? `https://t.me/${chat.channel_id.slice(1)}`
                              : chat.channel_id.startsWith('http') 
                                ? chat.channel_id 
                                : `https://t.me/${chat.channel_id}`;
                            
                            if (window.Telegram?.WebApp) {
                              window.Telegram.WebApp.openTelegramLink(url);
                            } else {
                              window.open(url, '_blank');
                            }
                            hapticFeedback('light');
                          }}
                          className="tg-button tg-button-ghost tg-button-sm tg-p-2"
                        >
                          <ExternalLink size={16} />
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </>
          ) : userChats.length === 0 ? (
            <div className="tg-card tg-text-center tg-py-8 tg-slide-up">
              <Users size={48} className="tg-text-secondary tg-mx-auto tg-mb-4" />
              <h3 className="tg-text-lg tg-font-semibold tg-text-primary tg-mb-2">
                Нет добавленных чатов
              </h3>
              <p className="tg-text-sm tg-text-secondary tg-mb-4">
                Добавьте чаты для начала рассылки сообщений
              </p>
              <button
                onClick={() => document.querySelector('input')?.focus()}
                className="tg-button tg-button-primary"
              >
                <Plus size={16} />
                Добавить первый чат
                <ArrowRight size={16} />
              </button>
            </div>
          ) : (
            <div className="tg-card tg-text-center tg-py-8 tg-slide-up">
              <Search size={48} className="tg-text-secondary tg-mx-auto tg-mb-4" />
              <h3 className="tg-text-lg tg-font-semibold tg-text-primary tg-mb-2">
                Чаты не найдены
              </h3>
              <p className="tg-text-sm tg-text-secondary tg-mb-4">
                Попробуйте изменить поисковый запрос
              </p>
              <button
                onClick={() => setSearchQuery('')}
                className="tg-button tg-button-secondary"
              >
                Сбросить поиск
              </button>
            </div>
          )}
        </div>

        {/* Help Section */}
        <div className="tg-card tg-mt-6 tg-card-elevated tg-slide-up">
          <div className="tg-flex tg-items-center tg-gap-3 tg-mb-4">
            <div className="tg-p-2 tg-rounded-lg tg-text-info">
              <HelpCircle size={20} />
            </div>
            <h3 className="tg-text-lg tg-font-semibold tg-text-primary">
              💡 Как добавлять чаты
            </h3>
          </div>
          
          <div className="tg-flex tg-flex-col tg-gap-3">
            <div className="tg-flex tg-items-start tg-gap-3">
              <div className="tg-badge tg-badge-info tg-badge-sm tg-mt-1">1</div>
              <span className="tg-text-sm tg-text-primary">
                Получите ссылку на чат или узнайте username
              </span>
            </div>
            <div className="tg-flex tg-items-start tg-gap-3">
              <div className="tg-badge tg-badge-info tg-badge-sm tg-mt-1">2</div>
              <span className="tg-text-sm tg-text-primary">
                Убедитесь, что ваш аккаунт имеет доступ к чату
              </span>
            </div>
            <div className="tg-flex tg-items-start tg-gap-3">
              <div className="tg-badge tg-badge-info tg-badge-sm tg-mt-1">3</div>
              <span className="tg-text-sm tg-text-primary">
                Добавьте чат используя форму выше
              </span>
            </div>
            <div className="tg-flex tg-items-start tg-gap-3">
              <div className="tg-badge tg-badge-info tg-badge-sm tg-mt-1">4</div>
              <span className="tg-text-sm tg-text-primary">
                Выберите чаты для участия в рассылке
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatsPage;