import React, { useEffect, useState } from 'react';
import { useTelegram } from '../../hooks/useTelegram';
import { api } from '../../api/client';
import type { User, SpamStatus, UserSelectedChat } from '../../types/api';
import { 
  Play, 
  Pause, 
  Image, 
  Video, 
  MessageSquare, 
  Clock,
  Send,
  X,
  Upload,
  CheckCircle,
  Settings,
  FileText,
  Activity,
  Users,
  Timer,
  Zap,
  AlertCircle,
  ArrowRight
} from 'lucide-react';
import { clsx } from 'clsx';

const SpamPage: React.FC = () => {
  const { user: telegramUser, hapticFeedback, showAlert, showConfirm } = useTelegram();
  const [user, setUser] = useState<User | null>(null);
  const [spamStatus, setSpamStatus] = useState<SpamStatus | null>(null);
  const [selectedChats, setSelectedChats] = useState<UserSelectedChat[]>([]);
  const [message, setMessage] = useState('');
  const [interval, setInterval] = useState(300); // 5 minutes default
  const [photo, setPhoto] = useState<File | null>(null);
  const [video, setVideo] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [stopping, setStopping] = useState(false);

  useEffect(() => {
    const loadData = async () => {
      if (!telegramUser) return;

      try {
        const [userData, spamData, chatsData] = await Promise.all([
          api.getUser(telegramUser.id),
          api.getSpamStatus(telegramUser.id),
          api.getUserSelectedChats(telegramUser.id)
        ]);
        
        setUser(userData);
        setSpamStatus(spamData);
        setSelectedChats(chatsData.filter(chat => chat.is_selected));
      } catch (error) {
        console.error('Failed to load spam data:', error);
        showAlert('Ошибка загрузки данных рассылки');
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [telegramUser, showAlert]);

  const handleStartSpam = async () => {
    if (!telegramUser || !message.trim()) {
      showAlert('Введите текст сообщения');
      return;
    }

    if (selectedChats.length === 0) {
      showAlert('Выберите хотя бы один чат для рассылки');
      return;
    }

    hapticFeedback('medium');
    
    const confirmed = await showConfirm(
      `Запустить рассылку в ${selectedChats.length} чатов с интервалом ${Math.floor(interval / 60)} мин?`
    );
    
    if (!confirmed) return;

    setStarting(true);
    
    try {
      const result = await api.startSpam({
        user_id: telegramUser.id,
        text: message,
        photo: photo || undefined,
        video: video || undefined,
        interval,
        target_chats: selectedChats.map(chat => chat.channel_id)
      });
      
      if (result.success) {
        hapticFeedback('success');
        showAlert('Рассылка запущена!');
        
        // Refresh spam status
        const updatedStatus = await api.getSpamStatus(telegramUser.id);
        setSpamStatus(updatedStatus);
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to start spam:', error);
      showAlert('Ошибка запуска рассылки');
    } finally {
      setStarting(false);
    }
  };

  const handleStopSpam = async () => {
    if (!telegramUser) return;

    hapticFeedback('medium');
    
    const confirmed = await showConfirm('Остановить рассылку?');
    
    if (!confirmed) return;

    setStopping(true);
    
    try {
      const result = await api.stopSpam(telegramUser.id);
      
      if (result.success) {
        hapticFeedback('success');
        showAlert('Рассылка остановлена');
        
        // Refresh spam status
        const updatedStatus = await api.getSpamStatus(telegramUser.id);
        setSpamStatus(updatedStatus);
      } else {
        showAlert(result.message);
      }
    } catch (error) {
      console.error('Failed to stop spam:', error);
      showAlert('Ошибка остановки рассылки');
    } finally {
      setStopping(false);
    }
  };

  const handlePhotoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) { // 10MB limit
        showAlert('Размер фото не должен превышать 10MB');
        return;
      }
      setPhoto(file);
      hapticFeedback('light');
    }
  };

  const handleVideoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 50 * 1024 * 1024) { // 50MB limit
        showAlert('Размер видео не должен превышать 50MB');
        return;
      }
      setVideo(file);
      hapticFeedback('light');
    }
  };

  const removePhoto = () => {
    setPhoto(null);
    hapticFeedback('light');
  };

  const removeVideo = () => {
    setVideo(null);
    hapticFeedback('light');
  };

  if (loading) {
    return (
      <div className="tg-loading-page">
        <div className="tg-loading tg-loading-lg"></div>
        <span className="tg-text-sm tg-text-secondary">Загрузка рассылки...</span>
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
                Для использования функций рассылки необходимо оформить подписку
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
            📢 Рассылка
          </h1>
          <p className="tg-text-base tg-text-secondary">
            Управление автоматической рассылкой сообщений
          </p>
        </div>

        {/* Current Status */}
        <div className={clsx(
          'tg-card tg-mb-6 tg-scale-in',
          spamStatus?.is_running ? 'tg-card-success' : 'tg-card-secondary'
        )}>
          <div className="tg-flex tg-items-center tg-gap-3 tg-mb-4">
            <div className={clsx(
              'tg-p-3 tg-rounded-lg',
              spamStatus?.is_running ? 'tg-text-success' : 'tg-text-secondary'
            )}>
              {spamStatus?.is_running ? (
                <Activity size={24} />
              ) : (
                <Pause size={24} />
              )}
            </div>
            <div className="tg-flex-1">
              <h2 className="tg-text-lg tg-font-semibold tg-text-primary tg-mb-1">
                {spamStatus?.is_running ? '🟢 Рассылка активна' : '⏸️ Рассылка неактивна'}
              </h2>
              <p className="tg-text-sm tg-text-secondary">
                {spamStatus?.is_running 
                  ? `Отправлено ${spamStatus.messages_sent} сообщений в ${spamStatus.target_chats.length} чатов`
                  : 'Настройте параметры и запустите рассылку'
                }
              </p>
            </div>
          </div>
          
          {spamStatus?.is_running ? (
            <div className="tg-flex tg-flex-col tg-gap-3">
              <div className="tg-flex tg-justify-between tg-items-center tg-text-sm">
                <div className="tg-flex tg-items-center tg-gap-2">
                  <MessageSquare className="tg-text-success" size={16} />
                  <span className="tg-text-primary">Отправлено:</span>
                </div>
                <span className="tg-font-semibold tg-text-success">
                  {spamStatus.messages_sent} сообщений
                </span>
              </div>
              
              <div className="tg-flex tg-justify-between tg-items-center tg-text-sm">
                <div className="tg-flex tg-items-center tg-gap-2">
                  <Users className="tg-text-success" size={16} />
                  <span className="tg-text-primary">Чатов:</span>
                </div>
                <span className="tg-font-semibold tg-text-success">
                  {spamStatus.target_chats.length}
                </span>
              </div>

              {spamStatus.current_chat && (
                <div className="tg-p-3 tg-rounded-lg" style={{backgroundColor: 'rgba(34, 197, 94, 0.1)'}}>
                  <div className="tg-text-sm tg-text-secondary tg-mb-1">Текущий чат:</div>
                  <div className="tg-text-sm tg-font-medium tg-text-success tg-break-all">
                    {spamStatus.current_chat}
                  </div>
                </div>
              )}

              <button 
                onClick={handleStopSpam}
                disabled={stopping}
                className="tg-button tg-button-destructive tg-button-full"
              >
                {stopping ? (
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <div className="tg-loading tg-loading-sm"></div>
                    Остановка...
                  </div>
                ) : (
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Pause size={16} />
                    Остановить рассылку
                  </div>
                )}
              </button>
            </div>
          ) : (
            <div className="tg-text-center tg-py-4">
              <Pause size={32} className="tg-text-secondary tg-mx-auto tg-mb-2" />
              <p className="tg-text-sm tg-text-secondary">
                Рассылка неактивна. Настройте параметры и запустите
              </p>
            </div>
          )}
        </div>

        {/* Spam Configuration */}
        {!spamStatus?.is_running && (
          <div className="tg-flex tg-flex-col tg-gap-6">
            {/* Message Text */}
            <div className="tg-card tg-slide-up">
              <div className="tg-flex tg-items-center tg-gap-3 tg-mb-4">
                <div className="tg-p-2 tg-rounded-lg tg-text-primary">
                  <FileText size={20} />
                </div>
                <h2 className="tg-text-lg tg-font-semibold tg-text-primary">
                  💬 Текст сообщения
                </h2>
              </div>
              
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Введите текст для рассылки..."
                className="tg-input tg-min-h-[120px] tg-resize-none tg-mb-3"
                maxLength={4000}
              />
              
              <div className="tg-flex tg-justify-between tg-items-center">
                <div className="tg-text-sm tg-text-secondary">
                  {message.length}/4000 символов
                </div>
                {message.length > 3500 && (
                  <div className="tg-badge tg-badge-warning">
                    <AlertCircle size={12} />
                    Близко к лимиту
                  </div>
                )}
              </div>
            </div>

            {/* Media Attachments */}
            <div className="tg-card tg-slide-up">
              <div className="tg-flex tg-items-center tg-gap-3 tg-mb-4">
                <div className="tg-p-2 tg-rounded-lg tg-text-info">
                  <Upload size={20} />
                </div>
                <h2 className="tg-text-lg tg-font-semibold tg-text-primary">
                  📁 Медиафайлы
                </h2>
              </div>
              
              <div className="tg-grid tg-grid-cols-2 tg-gap-4">
                {/* Photo Upload */}
                <div>
                  {photo ? (
                    <div className="tg-relative">
                      <div className="tg-border tg-rounded-lg tg-p-3">
                        <div className="tg-flex tg-items-center tg-gap-2 tg-mb-2">
                          <Image size={16} className="tg-text-info" />
                          <span className="tg-text-sm tg-font-medium tg-text-primary">Фото</span>
                        </div>
                        <div className="tg-text-sm tg-text-secondary tg-truncate tg-mb-1">
                          {photo.name}
                        </div>
                        <div className="tg-text-xs tg-text-secondary">
                          {(photo.size / 1024 / 1024).toFixed(1)} MB
                        </div>
                      </div>
                      <button
                        onClick={removePhoto}
                        className="tg-absolute -tg-top-2 -tg-right-2 tg-w-6 tg-h-6 tg-bg-red-500 tg-text-white tg-rounded-full tg-flex tg-items-center tg-justify-center"
                      >
                        <X size={12} />
                      </button>
                    </div>
                  ) : (
                    <label className="tg-button tg-button-secondary tg-button-full tg-cursor-pointer tg-h-auto tg-p-4">
                      <input
                        type="file"
                        accept="image/*"
                        onChange={handlePhotoChange}
                        className="tg-hidden"
                      />
                      <div className="tg-flex tg-flex-col tg-items-center tg-gap-2">
                        <Image size={24} />
                        <span className="tg-text-sm">Добавить фото</span>
                        <span className="tg-text-xs tg-text-secondary">до 10 МБ</span>
                      </div>
                    </label>
                  )}
                </div>

                {/* Video Upload */}
                <div>
                  {video ? (
                    <div className="tg-relative">
                      <div className="tg-border tg-rounded-lg tg-p-3">
                        <div className="tg-flex tg-items-center tg-gap-2 tg-mb-2">
                          <Video size={16} className="tg-text-destructive" />
                          <span className="tg-text-sm tg-font-medium tg-text-primary">Видео</span>
                        </div>
                        <div className="tg-text-sm tg-text-secondary tg-truncate tg-mb-1">
                          {video.name}
                        </div>
                        <div className="tg-text-xs tg-text-secondary">
                          {(video.size / 1024 / 1024).toFixed(1)} MB
                        </div>
                      </div>
                      <button
                        onClick={removeVideo}
                        className="tg-absolute -tg-top-2 -tg-right-2 tg-w-6 tg-h-6 tg-bg-red-500 tg-text-white tg-rounded-full tg-flex tg-items-center tg-justify-center"
                      >
                        <X size={12} />
                      </button>
                    </div>
                  ) : (
                    <label className="tg-button tg-button-secondary tg-button-full tg-cursor-pointer tg-h-auto tg-p-4">
                      <input
                        type="file"
                        accept="video/*"
                        onChange={handleVideoChange}
                        className="tg-hidden"
                      />
                      <div className="tg-flex tg-flex-col tg-items-center tg-gap-2">
                        <Video size={24} />
                        <span className="tg-text-sm">Добавить видео</span>
                        <span className="tg-text-xs tg-text-secondary">до 50 МБ</span>
                      </div>
                    </label>
                  )}
                </div>
              </div>
            </div>

            {/* Interval Settings */}
            <div className="tg-card tg-slide-up">
              <div className="tg-flex tg-items-center tg-gap-3 tg-mb-4">
                <div className="tg-p-2 tg-rounded-lg tg-text-accent">
                  <Timer size={20} />
                </div>
                <h2 className="tg-text-lg tg-font-semibold tg-text-primary">
                  ⏱️ Интервал отправки
                </h2>
              </div>
              
              <div className="tg-flex tg-flex-col tg-gap-4">
                <div>
                  <div className="tg-flex tg-justify-between tg-items-center tg-mb-3">
                    <label className="tg-text-sm tg-font-medium tg-text-primary">
                      Пауза между сообщениями
                    </label>
                    <div className="tg-badge tg-badge-info">
                      {Math.floor(interval / 60)} мин {interval % 60} сек
                    </div>
                  </div>
                  
                  <input
                    type="range"
                    min="60"
                    max="3600"
                    step="30"
                    value={interval}
                    onChange={(e) => setInterval(Number(e.target.value))}
                    className="tg-w-full tg-accent-color"
                  />
                  
                  <div className="tg-flex tg-justify-between tg-text-xs tg-text-secondary tg-mt-2">
                    <span>1 мин</span>
                    <span>60 мин</span>
                  </div>
                </div>

                <div className="tg-p-3 tg-rounded-lg" style={{backgroundColor: 'rgba(255, 193, 7, 0.1)'}}>
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Zap className="tg-text-warning" size={16} />
                    <span className="tg-text-sm tg-text-primary">
                      💡 Рекомендуется интервал не менее 5 минут для избежания блокировок
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Selected Chats */}
            <div className="tg-card tg-slide-up">
              <div className="tg-flex tg-items-center tg-justify-between tg-mb-4">
                <div className="tg-flex tg-items-center tg-gap-3">
                  <div className="tg-p-2 tg-rounded-lg tg-text-success">
                    <Users size={20} />
                  </div>
                  <h2 className="tg-text-lg tg-font-semibold tg-text-primary">
                    💬 Выбранные чаты
                  </h2>
                </div>
                <div className="tg-badge tg-badge-info">
                  {selectedChats.length} чатов
                </div>
              </div>
              
              {selectedChats.length > 0 ? (
                <div className="tg-flex tg-flex-col tg-gap-2 tg-max-h-40 tg-overflow-y-auto tg-mb-4">
                  {selectedChats.map((chat) => (
                    <div 
                      key={chat.id} 
                      className="tg-flex tg-items-center tg-gap-3 tg-p-3 tg-rounded-lg tg-border"
                    >
                      <CheckCircle size={16} className="tg-text-success" />
                      <span className="tg-text-sm tg-text-primary tg-truncate tg-flex-1">
                        {chat.channel_id}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="tg-text-center tg-py-6 tg-mb-4">
                  <Users size={32} className="tg-text-secondary tg-mx-auto tg-mb-3" />
                  <p className="tg-text-sm tg-text-secondary tg-mb-4">
                    Не выбрано ни одного чата для рассылки
                  </p>
                  <button 
                    onClick={() => window.location.href = '/chats'}
                    className="tg-button tg-button-primary"
                  >
                    <Users size={16} />
                    Добавить чаты
                    <ArrowRight size={16} />
                  </button>
                </div>
              )}
            </div>

            {/* Start Button */}
            <div className="tg-slide-up">
              <button
                onClick={handleStartSpam}
                disabled={starting || !message.trim() || selectedChats.length === 0}
                className={clsx(
                  'tg-button tg-button-full tg-p-4',
                  (!message.trim() || selectedChats.length === 0)
                    ? 'tg-button-ghost'
                    : 'tg-button-success'
                )}
              >
                {starting ? (
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <div className="tg-loading tg-loading-sm"></div>
                    <span>Запуск рассылки...</span>
                  </div>
                ) : (
                  <div className="tg-flex tg-items-center tg-gap-2">
                    <Send size={20} />
                    <span className="tg-text-base tg-font-semibold">
                      🚀 Запустить рассылку
                    </span>
                  </div>
                )}
              </button>
              
              {(!message.trim() || selectedChats.length === 0) && (
                <div className="tg-text-center tg-mt-3">
                  <p className="tg-text-sm tg-text-secondary">
                    {!message.trim() ? 'Введите текст сообщения' : 'Выберите чаты для рассылки'}
                  </p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default SpamPage;