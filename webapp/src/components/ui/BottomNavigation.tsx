import React from 'react';
import { Home, CreditCard, MessageSquare, Users, Shield } from 'lucide-react';
import { clsx } from 'clsx';

interface Tab {
  id: string;
  label: string;
  icon: React.ComponentType<any>;
  path: string;
}

interface BottomNavigationProps {
  currentPath: string;
  onNavigate: (path: string) => void;
  showAdminTab?: boolean;
}

const BottomNavigation: React.FC<BottomNavigationProps> = ({
  currentPath,
  onNavigate,
  showAdminTab = false
}) => {
  const tabs: Tab[] = [
    { id: 'home', label: 'Главная', icon: Home, path: '/' },
    { id: 'subscription', label: 'Подписка', icon: CreditCard, path: '/subscription' },
    { id: 'spam', label: 'Рассылка', icon: MessageSquare, path: '/spam' },
    { id: 'chats', label: 'Чаты', icon: Users, path: '/chats' },
    ...(showAdminTab ? [{ id: 'admin', label: 'Админ', icon: Shield, path: '/admin' }] : [])
  ];

  return (
    <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 safe-area-bottom shadow-lg">
      <div className="flex items-center justify-around py-2 px-1">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = currentPath === tab.path;
          
          return (
            <button
              key={tab.id}
              onClick={(e) => {
                e.preventDefault();
                e.stopPropagation();
                console.log('Button clicked:', tab.path);
                onNavigate(tab.path);
              }}
              style={{ touchAction: 'manipulation' }}
              className={clsx(
                'flex flex-col items-center justify-center px-3 py-2 rounded-lg transition-all duration-200',
                'min-w-[60px] max-w-[80px] flex-1 cursor-pointer select-none',
                'pointer-events-auto active:scale-95 active:bg-gray-100',
                isActive 
                  ? 'bg-blue-50 text-blue-500' 
                  : 'text-gray-600 hover:text-gray-800 hover:bg-gray-50'
              )}
            >
              <Icon size={20} className="mb-1" />
              <span className="text-xs font-medium leading-none">
                {tab.label}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};

export default BottomNavigation;