import React, { useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useTelegram } from './hooks/useTelegram';
import { applyTheme } from './utils/theme';
import Layout from './components/layouts/Layout';
import NewHomePage from './components/pages/NewHomePage';
import NewSubscriptionPage from './components/pages/NewSubscriptionPage';
import SpamPage from './components/pages/SpamPage';
import ChatsPage from './components/pages/ChatsPage';
import AdminPage from './components/pages/AdminPage';
import LoadingPage from './components/pages/LoadingPage';
import './styles/globals.css';

const App: React.FC = () => {
  const { isReady, colorScheme, user } = useTelegram();

  useEffect(() => {
    applyTheme(colorScheme);
  }, [colorScheme]);

  if (!isReady) {
    return <LoadingPage />;
  }

  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<NewHomePage />} />
          <Route path="/subscription" element={<NewSubscriptionPage />} />
          <Route path="/spam" element={<SpamPage />} />
          <Route path="/chats" element={<ChatsPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </Router>
  );
};

export default App;