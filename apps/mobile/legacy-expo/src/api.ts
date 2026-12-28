import { createClient, type Session } from '@supabase/supabase-js';
import * as SecureStore from 'expo-secure-store';

// Never silently fall back to an emulator-only address in a release build.
// Configure EXPO_PUBLIC_API_URL in apps/mobile/.env for local development
// and in the EAS "production" environment for standalone production builds.
const API_URL = (process.env.EXPO_PUBLIC_API_URL || '').replace(/\/$/, '');
const SUPABASE_URL = process.env.EXPO_PUBLIC_SUPABASE_URL || '';
const SUPABASE_KEY = process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY || '';

const secureStorage = {
  getItem: (key: string) => SecureStore.getItemAsync(key),
  setItem: (key: string, value: string) => SecureStore.setItemAsync(key, value),
  removeItem: (key: string) => SecureStore.deleteItemAsync(key),
};

export const supabase = SUPABASE_URL && SUPABASE_KEY
  ? createClient(SUPABASE_URL, SUPABASE_KEY, {
      auth: { storage: secureStorage, autoRefreshToken: true, persistSession: true, detectSessionInUrl: false },
    })
  : null;

export type Account = { id: string; name: string; account_type: string; currency: string; opening_balance: number; balance: number; is_archived: boolean };
export type Category = { id: string; name: string; type: 'income' | 'expense' | 'both' };
export type Transaction = { id: string; description: string; amount: number; transaction_type: 'income' | 'expense' | 'transfer' | 'refund'; date: string; account_id: string; category_id?: string | null; currency: string; merchant?: string | null };
export type Budget = { id: string; name?: string | null; amount: number; currency: string; spent: number; remaining: number; percentage: number; period: string };
export type Goal = { id: string; title: string; target_amount: number; current_amount: number; currency: string; progress_percentage: number; remaining: number };
export type Notification = { id: string; title?: string; message?: string; body?: string; is_read?: boolean; read_at?: string | null; created_at?: string };

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  if (!supabase) throw new Error('Configure the Supabase URL and publishable/anon key for this build.');
  if (!API_URL) throw new Error('The SmartSpend API URL is not configured. Set EXPO_PUBLIC_API_URL to the public HTTPS backend URL and rebuild the app.');
  const { data: { session } } = await supabase.auth.getSession();
  if (!session?.access_token) throw new Error('Your session has expired. Please sign in again.');
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${session.access_token}`, ...(options.headers || {}) },
  });
  if (response.status === 204) return undefined as T;
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || payload.message || `Request failed (${response.status})`);
  return payload as T;
}

export const api = {
  askAssistant: (question: string, history: Array<{ role: 'user' | 'assistant'; text: string }> = []) => request<{ answer: string; suggestions: string[]; disclaimer?: string; provider?: string }>("/ai/assistant/chat", { method: "POST", body: JSON.stringify({ question, history: history.slice(-10) }) }),
  me: () => request<{ id: string; email: string; full_name?: string | null }>('/auth/me'),
  accounts: () => request<{ accounts: Account[] }>('/accounts/'),
  categories: () => request<{ categories: Category[] }>('/categories/'),
  transactions: () => request<{ transactions: Transaction[]; total_count: number }>('/transactions/?per_page=50&page=1'),
  financialForecast: (months = 3) => request<{ available: boolean; reason?: string; forecast?: Array<{ month: string; estimated_expense_minor: number; lower_minor: number; upper_minor: number }> }>('/ai/financial-intelligence/forecast?months=' + months),
  unusualActivity: (days = 30) => request<{ available: boolean; reason?: string; anomalies: Array<{ date: string; description: string; amount_minor: number; reasons: string[]; label: string }> }>('/ai/financial-intelligence/anomalies?days=' + days),
  predictCategory: (input: { description: string; merchant?: string; transaction_type: 'income' | 'expense' }) => request<{ category_id: string; category_name: string; confidence: number; alternatives: { category_id: string; category_name: string; confidence: number }[]; model_version: string }>('/ai/categorization/predict', { method: 'POST', body: JSON.stringify(input) }),
  submitCategoryFeedback: (input: { description: string; transaction_type: 'income' | 'expense'; predicted_category_id?: string; corrected_category_id: string; amount?: number }) => request<{ id: string; message: string }>('/ai/categorization/feedback', { method: 'POST', body: JSON.stringify(input) }),
  budgets: () => request<{ budgets: Budget[] }>('/budgets'),
  goals: () => request<{ goals: Goal[] }>('/goals'),
  notifications: () => request<{ notifications: Notification[] }>('/notifications'),
  addTransaction: (input: { description: string; amount: number; transaction_type: 'income' | 'expense'; date: string; account_id: string; category_id?: string; currency: string }) => request<Transaction>('/transactions/', { method: 'POST', body: JSON.stringify(input) }),
  markNotificationRead: (id: string) => request(`/notifications/${id}/read`, { method: 'PATCH', body: '{}' }),
  registerReceipt: (input: { file_path: string; file_size: number; mime_type: 'image/jpeg' | 'image/png' | 'image/webp' | 'application/pdf' }) => request<{ id: string }>('/receipts', { method: 'POST', body: JSON.stringify(input) }),
  scanReceipt: (id: string) => request<{ receipt: { extracted_merchant?: string; extracted_total?: number; extracted_date?: string }; message: string }>(`/ai/expense-input/receipt/${id}/scan`, { method: 'POST' }),
  parseVoiceExpense: (transcript: string) => request<{ amount: number; transaction_type: 'income' | 'expense'; date: string; category_id: string | null; category_name: string | null; description: string; merchant: string | null; needs_review: boolean }>('/ai/expense-input/voice/parse', { method: 'POST', body: JSON.stringify({ transcript }) }),
};

export async function signIn(email: string, password: string): Promise<Session> {
  if (!supabase) throw new Error('Configure Supabase in apps/mobile/.env first.');
  const { data, error } = await supabase.auth.signInWithPassword({ email: email.trim(), password });
  if (error) throw error;
  if (!data.session) throw new Error('Supabase did not return a session.');
  return data.session;
}
export async function signUp(email: string, password: string, fullName: string): Promise<Session | null> {
  if (!supabase) throw new Error('Configure Supabase in apps/mobile/.env first.');
  const { data, error } = await supabase.auth.signUp({ email: email.trim(), password, options: { data: { full_name: fullName.trim() } } });
  if (error) throw error;
  return data.session;
}

export async function uploadReceipt(uri: string, mimeType: 'image/jpeg' | 'image/png' | 'image/webp' = 'image/jpeg') {
  if (!supabase) throw new Error('Configure Supabase in apps/mobile/.env first.');
  const { data: { user }, error: userError } = await supabase.auth.getUser();
  if (userError || !user) throw new Error('Please sign in again before uploading a receipt.');
  const response = await fetch(uri);
  if (!response.ok) throw new Error('Could not read the selected receipt image.');
  const bytes = await response.arrayBuffer();
  if (bytes.byteLength > 10 * 1024 * 1024) throw new Error('Receipt image must be 10 MB or smaller.');
  const filePath = `${user.id}/${Date.now()}-mobile-receipt.${mimeType === 'image/png' ? 'png' : mimeType === 'image/webp' ? 'webp' : 'jpg'}`;
  const bucket = process.env.EXPO_PUBLIC_SUPABASE_RECEIPTS_BUCKET || 'receipts';
  const { error } = await supabase.storage.from(bucket).upload(filePath, bytes, { contentType: mimeType, upsert: false });
  if (error) throw new Error(`Receipt upload failed: ${error.message}`);
  let receipt: { id: string };
  try {
    receipt = await api.registerReceipt({ file_path: filePath, file_size: bytes.byteLength, mime_type: mimeType });
  } catch (error) {
    await supabase.storage.from(bucket).remove([filePath]);
    throw error;
  }
  try {
    const scan = await api.scanReceipt(receipt.id);
    return { filePath, extracted: scan.receipt };
  } catch (error) {
    return { filePath, ocrError: (error as Error).message };
  }
}
