import axios from 'axios';

const envUrl = import.meta.env.VITE_API_BASE_URL;
const isRemoteHost =
  typeof window !== 'undefined' &&
  window.location.hostname !== 'localhost' &&
  window.location.hostname !== '127.0.0.1';
const baseUrl =
  isRemoteHost && (!envUrl || envUrl.includes('localhost'))
    ? '/api'
    : envUrl || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: baseUrl,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('hisab_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('hisab_token');
      localStorage.removeItem('hisab_user');
    }
    return Promise.reject(error);
  },
);

export function formatCurrency(amount: number | string, currency = 'INR'): string {
  const numericValue = typeof amount === 'string' ? Number(amount) : amount;
  if (Number.isNaN(numericValue)) return '₹0.00';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency,
    maximumFractionDigits: 2,
  }).format(numericValue);
}

export function extractErrorMessage(err: unknown, fallback = 'Request failed'): string {
  if (axios.isAxiosError(err)) {
    if (err.code === 'ECONNABORTED') return 'Request timed out. The server may be waking up—please try again.';
    if (!err.response) return 'Cannot reach backend server. Please check your connection or wait a moment if the server is waking up.';
    const detail = err.response.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
    return err.message || fallback;
  }
  if (err instanceof Error) return err.message;
  return fallback;
}
