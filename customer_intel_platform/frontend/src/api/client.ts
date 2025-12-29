import axios from 'axios';

const API_URL = '/api/v1'; // Proxied by Vite

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor: Inject JWT
apiClient.interceptors.request.use((config) => {
  // In a real app, get from localStorage or AuthProvider
  const token = localStorage.getItem('token'); 
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Feedback API Types
export interface FeedbackItem {
  id: string;
  source: string;
  content: string;
  metadata: {
    category: string;
    sentiment_score: number;
    urgency: string;
  };
  created_at: string;
}

export const fetchFeedback = async () => {
  const { data } = await apiClient.get<FeedbackItem[]>('/feedback/');
  return data;
};