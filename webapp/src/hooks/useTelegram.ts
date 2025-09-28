import { useEffect, useState, useCallback } from 'react';
import type { TelegramWebApp, TelegramUser } from '../types/telegram';

interface UseTelegramReturn {
  tg: TelegramWebApp | null;
  user: TelegramUser | null;
  colorScheme: 'light' | 'dark';
  isReady: boolean;
  hapticFeedback: (type: 'light' | 'medium' | 'heavy' | 'error' | 'success' | 'warning') => void;
  showAlert: (message: string) => void;
  showConfirm: (message: string) => Promise<boolean>;
  closeApp: () => void;
  expand: () => void;
}

export const useTelegram = (): UseTelegramReturn => {
  const [tg, setTg] = useState<TelegramWebApp | null>(null);
  const [user, setUser] = useState<TelegramUser | null>(null);
  const [colorScheme, setColorScheme] = useState<'light' | 'dark'>('light');
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    const telegram = window.Telegram?.WebApp;
    
    if (telegram) {
      setTg(telegram);
      setUser(telegram.initDataUnsafe?.user || null);
      setColorScheme(telegram.colorScheme);
      
      // Initialize the app
      telegram.ready();
      telegram.expand();
      setIsReady(true);

      // Listen for theme changes
      const onThemeChanged = () => {
        setColorScheme(telegram.colorScheme);
      };
      
      // For older Telegram versions that don't have the event listener
      const interval = setInterval(() => {
        if (telegram.colorScheme !== colorScheme) {
          setColorScheme(telegram.colorScheme);
        }
      }, 1000);

      return () => {
        clearInterval(interval);
      };
    } else {
      console.warn('Telegram WebApp is not available');
      // For development without Telegram
      setIsReady(true);
    }
  }, [colorScheme]);

  const hapticFeedback = useCallback((type: 'light' | 'medium' | 'heavy' | 'error' | 'success' | 'warning') => {
    if (tg?.HapticFeedback) {
      if (type === 'error' || type === 'success' || type === 'warning') {
        tg.HapticFeedback.notificationOccurred(type);
      } else {
        tg.HapticFeedback.impactOccurred(type);
      }
    }
  }, [tg]);

  const showAlert = useCallback((message: string) => {
    if (tg) {
      tg.showAlert(message);
    } else {
      alert(message);
    }
  }, [tg]);

  const showConfirm = useCallback((message: string): Promise<boolean> => {
    return new Promise((resolve) => {
      if (tg) {
        tg.showConfirm(message, resolve);
      } else {
        resolve(confirm(message));
      }
    });
  }, [tg]);

  const closeApp = useCallback(() => {
    if (tg) {
      tg.close();
    }
  }, [tg]);

  const expand = useCallback(() => {
    if (tg) {
      tg.expand();
    }
  }, [tg]);

  return {
    tg,
    user,
    colorScheme,
    isReady,
    hapticFeedback,
    showAlert,
    showConfirm,
    closeApp,
    expand
  };
};