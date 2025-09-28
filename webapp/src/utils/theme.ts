// Theme utilities for Telegram Mini App
export const getThemeCSS = (colorScheme: 'light' | 'dark') => {
  const telegramColors = window.Telegram?.WebApp?.themeParams;
  
  const lightTheme = {
    '--tg-bg-color': telegramColors?.bg_color || '#ffffff',
    '--tg-text-color': telegramColors?.text_color || '#000000',
    '--tg-hint-color': telegramColors?.hint_color || '#999999',
    '--tg-link-color': telegramColors?.link_color || '#2481cc',
    '--tg-button-color': telegramColors?.button_color || '#2481cc',
    '--tg-button-text-color': telegramColors?.button_text_color || '#ffffff',
    '--tg-secondary-bg-color': telegramColors?.secondary_bg_color || '#f1f1f1',
    '--primary': '#2481cc',
    '--primary-foreground': '#ffffff',
    '--secondary': '#f1f1f1',
    '--secondary-foreground': '#000000',
    '--accent': '#0088cc',
    '--accent-foreground': '#ffffff',
    '--destructive': '#dc2626',
    '--destructive-foreground': '#ffffff',
    '--success': '#16a34a',
    '--success-foreground': '#ffffff',
    '--warning': '#f59e0b',
    '--warning-foreground': '#ffffff',
    '--border': '#e5e5e5',
    '--input': '#ffffff',
    '--ring': '#2481cc',
    '--radius': '8px'
  };

  const darkTheme = {
    '--tg-bg-color': telegramColors?.bg_color || '#212121',
    '--tg-text-color': telegramColors?.text_color || '#ffffff',
    '--tg-hint-color': telegramColors?.hint_color || '#708499',
    '--tg-link-color': telegramColors?.link_color || '#6ab7ff',
    '--tg-button-color': telegramColors?.button_color || '#5288c1',
    '--tg-button-text-color': telegramColors?.button_text_color || '#ffffff',
    '--tg-secondary-bg-color': telegramColors?.secondary_bg_color || '#181818',
    '--primary': '#5288c1',
    '--primary-foreground': '#ffffff',
    '--secondary': '#181818',
    '--secondary-foreground': '#ffffff',
    '--accent': '#6ab7ff',
    '--accent-foreground': '#000000',
    '--destructive': '#dc2626',
    '--destructive-foreground': '#ffffff',
    '--success': '#16a34a',
    '--success-foreground': '#ffffff',
    '--warning': '#f59e0b',
    '--warning-foreground': '#000000',
    '--border': '#333333',
    '--input': '#2c2c2c',
    '--ring': '#5288c1',
    '--radius': '8px'
  };

  return colorScheme === 'dark' ? darkTheme : lightTheme;
};

export const applyTheme = (colorScheme: 'light' | 'dark') => {
  const theme = getThemeCSS(colorScheme);
  const root = document.documentElement;
  
  Object.entries(theme).forEach(([property, value]) => {
    root.style.setProperty(property, value);
  });
  
  // Apply theme class to body
  document.body.className = colorScheme === 'dark' ? 'dark-theme' : 'light-theme';
};