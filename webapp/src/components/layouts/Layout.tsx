import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useTelegram } from '../../hooks/useTelegram';
import TopNavigation from '../ui/TopNavigation';
import { api } from '../../api/client';
import type { User } from '../../types/api';
import { Crown } from 'lucide-react';

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const { user: telegramUser, hapticFeedback } = useTelegram();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const initializeUser = async () => {
      if (!telegramUser) {
        setLoading(false);
        return;
      }

      try {
        // Try to get existing user or create new one
        const userData = await api.getUser(telegramUser.id);
        setUser(userData);
      } catch (error) {
        console.error('Failed to initialize user:', error);
        // User might not exist, create basic user data
        setUser({
          user_id: telegramUser.id,
          username: telegramUser.username,
          first_name: telegramUser.first_name,
          last_name: telegramUser.last_name,
          subscription_status: 'none',
          is_admin: false,
          is_trial_used: false
        });
      } finally {
        setLoading(false);
      }
    };

    initializeUser();
  }, [telegramUser]);

  const handleNavigate = (path: string) => {
    hapticFeedback('light');
    navigate(path);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-900">
        <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  // Check if user has access to admin panel
  const showAdminTab = user?.is_admin || false;

  return (
    <div className="min-h-screen bg-gray-900">
      {/* Header */}
      <div className="bg-gray-800 border-b border-gray-700">
        <div className="flex items-center justify-between px-4 py-3">
          <h1 className="text-white text-lg font-semibold">Rassilka</h1>
          {showAdminTab && (
            <div className="flex items-center gap-2">
              <Crown className="text-yellow-400" size={16} />
              <button
                onClick={() => handleNavigate('/admin')}
                className="text-yellow-400 text-sm font-medium hover:text-yellow-300"
              >
                Админ
              </button>
            </div>
          )}
        </div>
      </div>
      
      {/* Top Navigation */}
      <TopNavigation 
        currentPath={location.pathname}
        onNavigate={handleNavigate}
      />
      
      {/* Content */}
      <main>
        {children}
      </main>
    </div>
  );
};

export default Layout;