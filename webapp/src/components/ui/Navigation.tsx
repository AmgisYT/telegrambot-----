import React from 'react';
import { 
  Home, 
  CreditCard, 
  MessageSquare, 
  Users, 
  Settings 
} from 'lucide-react';

interface NavigationProps {
  currentPath: string;
  onNavigate: (path: string) => void;
  showAdminTab: boolean;
}

const Navigation: React.FC<NavigationProps> = ({ 
  currentPath, 
  onNavigate, 
  showAdminTab 
}) => {
  const navItems = [
    { 
      path: '/', 
      icon: Home, 
      label: 'Главная',
      emoji: '🏠'
    },
    { 
      path: '/subscription', 
      icon: CreditCard, 
      label: 'Подписка',
      emoji: '💳'
    },
    { 
      path: '/spam', 
      icon: MessageSquare, 
      label: 'Рассылка',
      emoji: '📢'
    },
    { 
      path: '/chats', 
      icon: Users, 
      label: 'Чаты',
      emoji: '💬'
    },
  ];

  if (showAdminTab) {
    navItems.push({
      path: '/admin',
      icon: Settings,
      label: 'Админ',
      emoji: '👑'
    });
  }

  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-[var(--tg-secondary-bg-color)] border-t border-[var(--border)] safe-area">
      <div className="flex">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentPath === item.path;
          
          return (
            <button
              key={item.path}
              onClick={() => onNavigate(item.path)}
              className={`flex-1 flex flex-col items-center py-2 px-1 transition-colors ${
                isActive 
                  ? 'text-[var(--tg-button-color)]' 
                  : 'text-[var(--tg-hint-color)]'
              }`}
            >
              <div className="text-lg mb-1">
                {item.emoji}
              </div>
              <span className="text-xs font-medium">
                {item.label}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
};

export default Navigation;