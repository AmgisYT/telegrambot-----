import React from 'react';

const LoadingPage: React.FC = () => {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[var(--tg-bg-color)] text-[var(--tg-text-color)]">
      <div className="text-center">
        <div className="text-4xl mb-4">🚀</div>
        <div className="loading mb-4"></div>
        <h2 className="text-xl font-semibold mb-2">Загрузка приложения</h2>
        <p className="text-[var(--tg-hint-color)]">
          Инициализация Telegram Mini App...
        </p>
      </div>
    </div>
  );
};

export default LoadingPage;