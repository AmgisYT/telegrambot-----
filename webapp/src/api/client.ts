import axios from 'axios';
import type {
  SubscriptionPlan,
  User,
  Channel,
  UserSelectedChat,
  TrialRequest,
  SpamSettings,
  SpamStatus,
  CreatePaymentRequest,
  PaymentResponse,
  AddChatRequest,
  StartSpamRequest,
  AdminAction
} from '../types/api';

// API client configuration
const API_BASE_URL = import.meta.env.MODE === 'production' ? '' : 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth
apiClient.interceptors.request.use((config) => {
  const initData = window.Telegram?.WebApp?.initData;
  if (initData) {
    config.headers['X-Telegram-Init-Data'] = initData;
  }
  return config;
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    throw error;
  }
);

export const api = {
  // User management
  getUser: async (userId: number): Promise<User> => {
    const response = await apiClient.get(`/users/${userId}`);
    return response.data;
  },

  updateUser: async (userId: number, userData: Partial<User>): Promise<User> => {
    const response = await apiClient.put(`/users/${userId}`, userData);
    return response.data;
  },

  // Subscription plans
  getSubscriptionPlans: async (): Promise<SubscriptionPlan[]> => {
    const response = await apiClient.get('/subscription-plans');
    return response.data;
  },

  // Payment
  createPayment: async (paymentData: CreatePaymentRequest): Promise<PaymentResponse> => {
    const response = await apiClient.post('/payments/create', paymentData);
    return response.data;
  },

  // Channels management
  getChannels: async (): Promise<Channel[]> => {
    const response = await apiClient.get('/channels');
    return response.data;
  },

  getUserSelectedChats: async (userId: number): Promise<UserSelectedChat[]> => {
    const response = await apiClient.get(`/users/${userId}/selected-chats`);
    return response.data;
  },

  addUserChat: async (chatData: AddChatRequest): Promise<{ success: boolean; message: string }> => {
    const response = await apiClient.post('/users/chats/add', chatData);
    return response.data;
  },

  toggleChatSelection: async (userId: number, chatId: string, isSelected: boolean): Promise<{ success: boolean }> => {
    const response = await apiClient.post('/users/chats/toggle', {
      user_id: userId,
      chat_id: chatId,
      is_selected: isSelected
    });
    return response.data;
  },

  // Spam management
  getSpamSettings: async (): Promise<SpamSettings> => {
    const response = await apiClient.get('/spam/settings');
    return response.data;
  },

  getSpamStatus: async (userId: number): Promise<SpamStatus> => {
    const response = await apiClient.get(`/spam/status/${userId}`);
    return response.data;
  },

  startSpam: async (spamData: StartSpamRequest): Promise<{ success: boolean; message: string }> => {
    const formData = new FormData();
    formData.append('user_id', spamData.user_id.toString());
    formData.append('text', spamData.text);
    formData.append('interval', spamData.interval.toString());
    formData.append('target_chats', JSON.stringify(spamData.target_chats));
    
    if (spamData.photo) {
      formData.append('photo', spamData.photo);
    }
    if (spamData.video) {
      formData.append('video', spamData.video);
    }

    const response = await apiClient.post('/spam/start', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  stopSpam: async (userId: number): Promise<{ success: boolean; message: string }> => {
    const response = await apiClient.post(`/spam/stop/${userId}`);
    return response.data;
  },

  // Trial requests
  getTrialRequests: async (): Promise<TrialRequest[]> => {
    const response = await apiClient.get('/trial-requests');
    return response.data;
  },

  createTrialRequest: async (userId: number): Promise<{ success: boolean; message: string }> => {
    const response = await apiClient.post('/trial-requests', { user_id: userId });
    return response.data;
  },

  // Admin actions
  performAdminAction: async (action: AdminAction): Promise<{ success: boolean; message: string }> => {
    const response = await apiClient.post('/admin/action', action);
    return response.data;
  },

  getAllUsers: async (): Promise<User[]> => {
    const response = await apiClient.get('/admin/users');
    return response.data;
  },

  searchUser: async (query: string): Promise<User[]> => {
    const response = await apiClient.get(`/admin/users/search?q=${encodeURIComponent(query)}`);
    return response.data;
  }
};

export default api;