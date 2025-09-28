import React from 'react';
import { Home, CreditCard, MessageSquare, Users, Menu } from 'lucide-react';
import { clsx } from 'clsx';

interface Tab {
  id: string;
  label: string;
  icon: React.ComponentType<any>;
  path: string;
}

interface TopNavigationProps {
  currentPath: string;
  onNavigate: (path: string) => void;
}

const TopNavigation: React.FC<TopNavigationProps> = ({
  currentPath,
  onNavigate
}) => {
  const tabs: Tab[] = [
    { id: 'home', label: 'Главная', icon: Home, path: '/' },
    { id: 'subscription', label: 'Подписка', icon: CreditCard, path: '/subscription' },
    { id: 'spam', label: 'Рассылка', icon: MessageSquare, path: '/spam' },
    { id: 'chats', label: 'Чаты', icon: Users, path: '/chats' }
  ];

  const handleTabClick = (path: string, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    
    // Haptic feedback
    if (window.Telegram?.WebApp?.HapticFeedback) {
      window.Telegram.WebApp.HapticFeedback.impactOccurred('light');
    }
    
    onNavigate(path);
  };

  const handleMenuClick = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    
    // Haptic feedback
    if (window.Telegram?.WebApp?.HapticFeedback) {
      window.Telegram.WebApp.HapticFeedback.impactOccurred('medium');
    }
    
    // Navigate to home or show menu
    onNavigate('/');
  };

  return (
    <div className="tg-top-nav">
      <div className="tg-flex tg-items-center tg-justify-between tg-w-full">
        {/* Menu Button */}
        <button
          onClick={handleMenuClick}
          className="tg-menu-button"
        >
          <Menu size={18} />
          <span>Меню</span>
        </button>
        
        {/* Navigation Tabs */}
        <div className="tg-flex">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = currentPath === tab.path;
            
            return (
              <button
                key={tab.id}
                onClick={(e) => handleTabClick(tab.path, e)}
                className={clsx(
                  'tg-top-nav-item tg-transition',
                  isActive && 'active'
                )}
              >
                <Icon size={20} className="tg-top-nav-icon" />
                <span className="tg-top-nav-label">
                  {tab.label}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default TopNavigation;