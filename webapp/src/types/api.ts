// API response types
export interface SubscriptionPlan {
  id: number;
  name: string;
  duration_days: number;
  price_usd: number;
  description: string;
}

export interface User {
  user_id: number;
  username?: string;
  first_name?: string;
  last_name?: string;
  subscription_status: 'active' | 'expired' | 'none';
  subscription_end?: string;
  is_admin: boolean;
  is_trial_used: boolean;
}

export interface Channel {
  CHANNEL: string;
  ADDITIONAL?: string;
}

export interface UserSelectedChat {
  id: number;
  user_id: number;
  channel_id: string;
  is_selected: boolean;
  created_date: string;
}

export interface TrialRequest {
  id: number;
  user_id: number;
  username?: string;
  status: 'pending' | 'approved' | 'rejected';
  request_date: string;
  admin_response_date?: string;
  admin_id?: number;
}

export interface SpamSettings {
  text: string;
  photo?: string;
  video?: string;
  interval: number;
}

export interface SpamStatus {
  is_running: boolean;
  target_chats: string[];
  current_chat?: string;
  messages_sent: number;
  started_at?: string;
}

// API request types
export interface CreatePaymentRequest {
  plan_id: number;
  user_id: number;
}

export interface PaymentResponse {
  payment_url: string;
  invoice_id: string;
}

export interface AddChatRequest {
  user_id: number;
  chat_link: string;
}

export interface StartSpamRequest {
  user_id: number;
  text: string;
  photo?: File;
  video?: File;
  interval: number;
  target_chats: string[];
}

export interface AdminAction {
  action: 'grant_subscription' | 'revoke_subscription' | 'approve_trial' | 'reject_trial';
  target_user_id: number;
  plan_id?: number;
  trial_request_id?: number;
}