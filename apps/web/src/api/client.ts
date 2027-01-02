import { createClient } from "@supabase/supabase-js";
import { Capacitor } from "@capacitor/core";
import { App } from "@capacitor/app";
import { Browser } from "@capacitor/browser";
const configuredApiUrl = import.meta.env.VITE_API_URL || "";
const configuredApiIsLocal =
  configuredApiUrl.startsWith("http://localhost") ||
  configuredApiUrl.startsWith("https://localhost") ||
  configuredApiUrl.startsWith("http://127.0.0.1") ||
  configuredApiUrl.startsWith("https://127.0.0.1");
// Keep localhost for browser development only. A production website or installed
// Android app must always talk to the deployed HTTPS API, never the developer PC.
const API_BASE_URL = configuredApiUrl && !configuredApiIsLocal
  ? configuredApiUrl
  : import.meta.env.DEV && !Capacitor.isNativePlatform()
    ? "http://localhost:8000"
    : "https://smartspend-api-ynfr.onrender.com";
const TOKEN_KEY = "smartspend_access_token";
const REFRESH_KEY = "smartspend_refresh_token";
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY as
  string | undefined;
export const supabase =
  supabaseUrl && supabaseAnonKey
    ? createClient(supabaseUrl, supabaseAnonKey, {
      auth: {
        // Native Google OAuth must use PKCE so Supabase returns an authorization
        // code to the app's custom-scheme callback.
        flowType: "pkce",
        detectSessionInUrl: true,
        persistSession: true,
        autoRefreshToken: true,
      },
    })
    : null;
export async function uploadReceiptFile(file: File): Promise<{ path: string }> {
  if (!supabase) throw new Error("Supabase is not configured.");
  const { data: authData, error: authError } = await supabase.auth.getUser();
  if (authError || !authData.user) throw new Error("Please sign in again before uploading a receipt.");
  const bucket = import.meta.env.VITE_SUPABASE_RECEIPTS_BUCKET || "receipts";
  const safeName = file.name.replace(/[^a-zA-Z0-9._-]/g, "_");
  const path = `${authData.user.id}/${crypto.randomUUID()}-${safeName}`;
  const { error } = await supabase.storage.from(bucket).upload(path, file, { contentType: file.type, upsert: false });
  if (error) throw new Error(`Receipt upload failed: ${error.message}`);
  return { path };
}
export async function uploadProfileAvatar(file: File): Promise<string> {
  if (!supabase) throw new Error("Supabase is not configured.");
  const { data: authData, error: authError } = await supabase.auth.getUser();
  if (authError || !authData.user) throw new Error("Please sign in again before uploading a profile photo.");
  const extension = file.type === "image/png" ? "png" : file.type === "image/webp" ? "webp" : file.type === "image/gif" ? "gif" : "jpg";
  const path = `${authData.user.id}/avatar.${extension}`;
  const { error } = await supabase.storage.from("avatars").upload(path, file, {
    upsert: true, contentType: file.type, cacheControl: "0",
  });
  if (error) throw new Error(`Profile photo upload failed: ${error.message}`);
  const { data } = supabase.storage.from("avatars").getPublicUrl(path);
  return `${data.publicUrl}?v=${Date.now()}`;
}

export async function deleteReceiptFile(path: string): Promise<void> {
  if (!supabase) throw new Error("Supabase is not configured.");
  const bucket = import.meta.env.VITE_SUPABASE_RECEIPTS_BUCKET || "receipts";
  const { error } = await supabase.storage.from(bucket).remove([path]);
  if (error) throw new Error(`Receipt file deletion failed: ${error.message}`);
}
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (
  token: string | null,
  refreshToken?: string | null,
) => {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
  if (refreshToken) localStorage.setItem(REFRESH_KEY, refreshToken);
  else if (!token) localStorage.removeItem(REFRESH_KEY);
};
// Coalesce simultaneous 401 responses into one refresh operation. Without this,
// parallel API requests can race refresh-token rotation and invalidate each other.
let refreshInFlight: Promise<boolean> | null = null;
function refreshAccessToken(): Promise<boolean> {
  if (!supabase) return Promise.resolve(false);
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const { data, error } = await supabase.auth.refreshSession();
        if (error || !data.session) return false;
        setToken(data.session.access_token, data.session.refresh_token);
        return true;
      } catch {
        return false;
      }
    })().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}
export function buildRequestHeaders(
  supplied: HeadersInit | undefined,
  token: string | null,
): Headers {
  // HeadersInit may be a Headers instance, a tuple array, or a plain object.
  // Normalize it before merging so caller-supplied headers are never silently lost.
  const headers = new Headers(supplied);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);
  else headers.delete("Authorization");
  return headers;
}

type ApiErrorPayload = {
  detail?: unknown;
  message?: unknown;
  error?: unknown;
};

/** Convert common FastAPI and gateway error payloads into useful user-facing text. */
export function formatApiErrorMessage(
  payload: unknown,
  status: number,
): string {
  const fallback = `Request failed (${status})`;
  if (typeof payload === "string" && payload.trim()) return payload.trim();
  if (!payload || typeof payload !== "object") return fallback;

  const body = payload as ApiErrorPayload;
  const candidate = body.detail ?? body.message ?? body.error;
  if (typeof candidate === "string" && candidate.trim()) return candidate.trim();
  if (Array.isArray(candidate)) {
    const messages = candidate
      .map((item) => {
        if (typeof item === "string") return item;
        if (!item || typeof item !== "object") return null;
        const entry = item as { msg?: unknown; loc?: unknown };
        if (typeof entry.msg !== "string") return null;
        const location = Array.isArray(entry.loc)
          ? entry.loc.filter((part) => typeof part === "string" || typeof part === "number").join(" → ")
          : "";
        return location ? `${location}: ${entry.msg}` : entry.msg;
      })
      .filter((message): message is string => Boolean(message));
    if (messages.length) return messages.join("; ");
  }
  return fallback;
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const send = (token: string | null) =>
    fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: buildRequestHeaders(init.headers, token),
    });
  let response = await send(getToken());
  if (response.status === 401 && (await refreshAccessToken()))
    response = await send(getToken());
  if (response.status === 204) return undefined as T;

  // Prefer reading the raw body so plain-text gateway errors remain useful.
  // Some lightweight fetch mocks expose only json(), so retain compatibility
  // with that valid test-double shape as well as the browser Response API.
  let body: unknown;
  let hasBody = false;
  if (typeof response.text === "function") {
    const rawBody = await response.text();
    hasBody = rawBody.length > 0;
    body = rawBody;
    if (hasBody) {
      try {
        body = JSON.parse(rawBody) as unknown;
      } catch {
        // Keep non-JSON response text for a useful error message.
      }
    }
  } else if (typeof response.json === "function") {
    try {
      body = await response.json();
      hasBody = body !== undefined && body !== null;
    } catch {
      body = undefined;
    }
  }

  if (!response.ok) {
    throw new Error(formatApiErrorMessage(body, response.status));
  }
  if (!hasBody) return undefined as T;
  return body as T;
}
export interface User {
  id: string;
  email: string;
  full_name?: string | null;
  avatar_url?: string | null;
}
export interface Account {
  id: string;
  name: string;
  account_type: string;
  currency: string;
  opening_balance: number;
  balance: number;
  is_archived: boolean;
}
export interface Category {
  id: string;
  name: string;
  type: "income" | "expense";
  parent_id?: string | null;
  is_system: boolean;
  is_active: boolean;
  icon?: string | null;
  color?: string | null;
}
export interface TransactionDraft { id: string; user_id: string; title: string; draft_type: "expense" | "income" | "transfer"; data: Record<string, unknown>; created_at: string; updated_at: string; }
export interface Transaction {
  id: string;
  description: string;
  amount: number;
  transaction_type: "income" | "expense" | "transfer" | "refund";
  date: string;
  account_id: string;
  category_id?: string | null;
  currency: string;
  merchant?: string | null;
  payment_method?: string | null;
  source_account_id?: string | null;
  dest_account_id?: string | null;
  original_transaction_id?: string | null;
}
export interface PeopleMoneyPayment { id: string; amount: number; payment_date: string; note: string; }
export interface PeopleMoneyItem {
 id: string; person_name: string; person_contact: string | null; kind: "lent" | "borrowed" | "entrusted" | "transfer";
 amount: number; paid: number; remaining: number; currency: string; transaction_date: string; due_date: string | null;
 purpose: string; status: "open" | "partially_paid" | "settled" | "overdue"; payments: PeopleMoneyPayment[];
}
export interface AuthResult {
  access_token: string;
  refresh_token: string;
  user: User;
}
export interface Budget {
  id: string;
  name: string | null;
  category_id: string | null;
  amount: number;
  currency: string;
  period: string;
  start_date: string;
  end_date: string | null;
  warning_thresholds: number[];
  spent: number;
  remaining: number;
  percentage: number;
  is_over_budget: boolean;
  triggered_thresholds: number[];
}
export interface Goal {
  id: string;
  title: string;
  target_amount: number;
  current_amount: number;
  currency: string;
  target_date: string | null;
  account_id: string | null;
  remaining: number;
  progress_percentage: number;
  required_monthly_contribution: number | null;
  is_completed: boolean;
}
export interface RecurringPayment {
  id: string;
  merchant: string;
  amount: number;
  currency: string;
  frequency: string;
  start_date: string;
  next_expected_date: string;
  status: string;
  day_of_month: number | null;
  day_of_week: number | null;
}
export interface Receipt {
  id: string;
  file_path: string;
  file_size: number;
  mime_type: string;
  status: string;
  extracted_merchant: string | null;
  extracted_date?: string | null;
  extracted_tax?: number | null;
  extracted_total: number | null;
  extracted_items?: Array<Record<string, unknown>> | null;
  ocr_raw_text?: string | null;
  confidence_scores?: Record<string, unknown> | null;
  created_at: string;
}
export interface Notification {
  id: string;
  type: string;
  title: string;
  message: string;
  read_at: string | null;
  created_at: string;
  data: Record<string, unknown> | null;
}
export interface Phase6Report {
  period: { start_date: string; end_date: string };
  income: number; expenses: number; net_cash_flow: number; transaction_count: number;
  category_spending: { category_id: string; amount: number }[];
  monthly_trend: { month: string; income: number; expenses: number }[];
  account_activity: { account_id: string; net_activity: number }[];
}
export type FinancialForecast = { available: boolean; reason?: string; history_days?: number; forecast?: Array<{ month: string; estimated_expense_minor: number; lower_minor: number; upper_minor: number }>; validation?: { mae_minor: number; rmse_minor: number; backtest_windows: number } | null; interval_note?: string };
export type AnomalyReport = { available: boolean; reason?: string; anomalies: Array<{ date: string; description: string; merchant?: string | null; amount_minor: number; reasons: string[]; label: string }>; disclaimer?: string };

export const api = {
  health: () => apiRequest<{ status: string; version: string }>("/health"),
  me: () => apiRequest<User>("/auth/me"),
  profile: () => apiRequest<{ user_id: string; email: string; full_name: string | null; avatar_url: string | null }>("/user/profile"),
  updateProfile: (data: { full_name?: string | null; avatar_url?: string | null }) =>
    apiRequest<{ user_id: string; email: string; full_name: string | null; avatar_url: string | null }>("/user/profile", {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  requestPasswordReset: async (email: string) => {
    if (!supabase) throw new Error("Supabase is not configured.");
    const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: `${window.location.origin}/` });
    if (error) throw error;
    return { message: "If an account exists, a password reset link has been sent." };
  },
  confirmPasswordReset: async (_token: string, new_password: string) => {
    if (!supabase) throw new Error("Supabase is not configured.");
    const { error } = await supabase.auth.updateUser({ password: new_password });
    if (error) throw error;
    return { message: "Password updated. Please sign in again." };
  },
  logout: async () => {
    if (!supabase) return { message: "Signed out" };
    const { error } = await supabase.auth.signOut();
    if (error) throw error;
    setToken(null);
    return { message: "Signed out" };
  },
  peopleMoneyItems: () => apiRequest<{ items: PeopleMoneyItem[] }>("/people-settlements/"),
  createPeopleMoneyItem: (data: Record<string, unknown>) => apiRequest<PeopleMoneyItem>("/people-settlements/", { method: "POST", body: JSON.stringify(data) }),
  recordPeopleMoneyPayment: (id: string, data: { amount: number; payment_date: string; note?: string }) => apiRequest<{ item_id: string; paid_minor: number; remaining_minor: number }>(`/people-settlements/${id}/payments`, { method: "POST", body: JSON.stringify(data) }),
  accounts: () => apiRequest<{ accounts: Account[] }>("/accounts/"),
  createAccount: (data: Partial<Account>) => apiRequest<Account>("/accounts/", { method: "POST", body: JSON.stringify(data) }),
  updateAccount: (id: string, data: Partial<Account>) => apiRequest<Account>(`/accounts/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  archiveAccount: (id: string) => apiRequest<void>(`/accounts/${id}`, { method: "DELETE" }),
  categories: () => apiRequest<{ categories: Category[] }>("/categories/"),
  createCategory: (data: Partial<Category>) => apiRequest<Category>("/categories/", { method: "POST", body: JSON.stringify(data) }),
  updateCategory: (id: string, data: Partial<Category>) => apiRequest<Category>(`/categories/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  archiveCategory: (id: string) => apiRequest<void>(`/categories/${id}`, { method: "DELETE" }),
  transactions: (query = "") => apiRequest<{ transactions: Transaction[]; total_count: number }>(`/transactions/${query}`),
  drafts: () => apiRequest<TransactionDraft[]>("/drafts/"),
  createDraft: (data: { title: string; draft_type: TransactionDraft["draft_type"]; data: Record<string, unknown> }) => apiRequest<TransactionDraft>("/drafts/", { method: "POST", body: JSON.stringify(data) }),
  updateDraft: (id: string, data: Partial<Pick<TransactionDraft, "title" | "draft_type" | "data">>) => apiRequest<TransactionDraft>(`/drafts/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteDraft: (id: string) => apiRequest<void>(`/drafts/${id}`, { method: "DELETE" }),
  predictCategory: (data: { description: string; merchant?: string | null; transaction_type: "income" | "expense" }) => apiRequest<{ category_id: string; category_name: string; confidence: number; alternatives: { category_id: string; category_name: string; confidence: number }[]; model_version: string; training_samples: number }>("/ai/categorization/predict", { method: "POST", body: JSON.stringify(data) }),
  submitCategoryFeedback: (data: { description: string; merchant?: string | null; transaction_type: "income" | "expense"; predicted_category_id?: string | null; corrected_category_id: string; amount?: number }) => apiRequest<{ id: string; message: string }>("/ai/categorization/feedback", { method: "POST", body: JSON.stringify(data) }),
  createTransaction: (data: Partial<Transaction>) => apiRequest<Transaction>("/transactions/", { method: "POST", body: JSON.stringify(data) }),
  updateTransaction: (id: string, data: Partial<Transaction>) => apiRequest<Transaction>(`/transactions/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteTransaction: (id: string) => apiRequest<void>(`/transactions/${id}`, { method: "DELETE" }),
  balances: () => apiRequest<{ accounts: { account_id: string; account_name: string; currency: string; balance: number }[] }>("/transactions/balances"),
  budgets: () => apiRequest<{ budgets: Budget[] }>("/budgets"),
  createBudget: (data: Record<string, unknown>) => apiRequest<Budget>("/budgets", { method: "POST", body: JSON.stringify(data) }),
  updateBudget: (id: string, data: Record<string, unknown>) => apiRequest<Budget>(`/budgets/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteBudget: (id: string) => apiRequest<void>(`/budgets/${id}`, { method: "DELETE" }),
  goals: () => apiRequest<{ goals: Goal[] }>("/goals"),
  createGoal: (data: Record<string, unknown>) => apiRequest<Goal>("/goals", { method: "POST", body: JSON.stringify(data) }),
  contributeGoal: (id: string, amount: number) => apiRequest<Goal>(`/goals/${id}/contributions`, { method: "POST", body: JSON.stringify({ amount }) }),
  deleteGoal: (id: string) => apiRequest<void>(`/goals/${id}`, { method: "DELETE" }),
  recurringPayments: () => apiRequest<{ recurring_payments: RecurringPayment[] }>("/recurring-payments"),
  createRecurringPayment: (data: Record<string, unknown>) => apiRequest<RecurringPayment>("/recurring-payments", { method: "POST", body: JSON.stringify(data) }),
  updateRecurringPayment: (id: string, data: Record<string, unknown>) => apiRequest<RecurringPayment>(`/recurring-payments/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteRecurringPayment: (id: string) => apiRequest<void>(`/recurring-payments/${id}`, { method: "DELETE" }),
  receipts: () => apiRequest<{ receipts: Receipt[] }>("/receipts"),
  scanReceipt: (id: string) => apiRequest<{ receipt: Receipt; raw_text: string; message: string }>(`/ai/expense-input/receipt/${id}/scan`, { method: "POST" }),
  checkExpenseDuplicate: (input: { amount: number; date: string; description: string; merchant?: string | null }) => apiRequest<{ possible_duplicate: boolean; matches: { id: string; description: string; merchant: string | null; date: string }[] }>("/ai/expense-input/duplicates/check", { method: "POST", body: JSON.stringify(input) }),
  parseVoiceExpense: (transcript: string) => apiRequest<{ amount: number; transaction_type: "income" | "expense"; date: string; category_id: string | null; category_name: string | null; description: string; merchant: string | null; needs_review: boolean; message: string }>("/ai/expense-input/voice/parse", { method: "POST", body: JSON.stringify({ transcript }) }),
  createReceipt: (data: Record<string, unknown>) => apiRequest<Receipt>("/receipts", { method: "POST", body: JSON.stringify(data) }),
  updateReceipt: (id: string, data: Record<string, unknown>) => apiRequest<Receipt>(`/receipts/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteReceipt: (id: string) => apiRequest<void>(`/receipts/${id}`, { method: "DELETE" }),
  notifications: () => apiRequest<{ notifications: Notification[]; unread_count: number }>("/notifications"),
  markNotificationRead: (id: string) => apiRequest<Notification>(`/notifications/${id}/read`, { method: "PATCH" }),
  markAllNotificationsRead: () => apiRequest<{ updated_count: number }>("/notifications/read-all", { method: "POST" }),
  deleteNotification: (id: string) => apiRequest<void>(`/notifications/${id}`, { method: "DELETE" }),
  financialForecast: (months = 3) => apiRequest<FinancialForecast>(`/ai/financial-intelligence/forecast?months=${months}`),
  unusualActivity: (days = 30) => apiRequest<AnomalyReport>(`/ai/financial-intelligence/anomalies?days=${days}`),
  askAssistant: (question: string, history: Array<{ role: "user" | "assistant"; text: string }> = []) => apiRequest<{ answer: string; data_available: boolean; suggestions: string[]; disclaimer?: string; provider?: string }>("/ai/assistant/chat", { method: "POST", signal: AbortSignal.timeout(22_000), body: JSON.stringify({ question, history: history.slice(-10) }) }),
  phase6Report: (start: string, end: string) => apiRequest<Phase6Report>(`/phase6/reports/summary?start_date=${start}&end_date=${end}`),
  exportTransactions: async () => {
    const response = await fetch(`${API_BASE_URL}/phase6/transactions/export.csv`, { headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {} });
    if (!response.ok) throw new Error("Could not export transactions.");
    return await response.blob();
  },
  importTransactions: async (file: File) => {
    const body = new FormData(); body.append("file", file);
    const response = await fetch(`${API_BASE_URL}/phase6/transactions/import`, { method: "POST", headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {}, body });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail || "Import failed.");
    return result as { imported: number; duplicates_skipped: number; errors: {row:number;error:string}[]; total_rows:number };
  },
};
export async function signInWithPassword(email: string, password: string) {
  if (!supabase) throw new Error("Configure VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.");
  // Route password verification through FastAPI so account + network limits are
  // enforced by the shared Redis store before Supabase Auth checks credentials.
  const response = await fetch(`${API_BASE_URL}/auth/supabase/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ email, password }),
  });
  const payload = await response.json().catch(() => ({})) as {
    access_token?: string;
    refresh_token?: string;
    detail?: string;
    message?: string;
    error?: string;
  };
  if (!response.ok) {
    if (response.status === 429) {
      const retryAfter = Number(response.headers.get("Retry-After") || 0);
      throw new Error(retryAfter > 0
        ? `Too many failed login attempts. Please try again in ${retryAfter} seconds.`
        : (payload.detail || payload.message || "Too many login attempts. Please try again later."));
    }
    throw new Error(formatApiErrorMessage(payload, response.status));
  }
  if (!payload.access_token || !payload.refresh_token) {
    throw new Error("Supabase did not return an active session.");
  }
  const { data, error } = await supabase.auth.setSession({
    access_token: payload.access_token,
    refresh_token: payload.refresh_token,
  });
  if (error) throw error;
  if (!data.session) throw new Error("Supabase did not persist the returned session.");
  setToken(data.session.access_token, data.session.refresh_token);
  const user = data.session.user;
  return {
    id: user.id,
    email: user.email ?? email,
    full_name: (user.user_metadata?.full_name as string | undefined) ?? null,
    avatar_url: (user.user_metadata?.avatar_url as string | undefined)
      ?? (user.user_metadata?.picture as string | undefined)
      ?? null,
  };
}

export async function signUpWithPassword(email: string, password: string, fullName: string) {
  if (!supabase) throw new Error("Configure VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.");
  const { data, error } = await supabase.auth.signUp({
    email,
    password,
    options: { data: { full_name: fullName }, emailRedirectTo: window.location.origin },
  });
  if (error) throw error;
  if (!data.session) {
    return { user: null, message: "Check your email to confirm your account, then sign in." };
  }
  setToken(data.session.access_token, data.session.refresh_token);
  const userId = data.user?.id ?? data.session.user.id;
  const userEmail = data.user?.email ?? data.session.user.email ?? email;
  return { user: { id: userId, email: userEmail, full_name: fullName }, message: "" };
}

export async function establishBackendSession() {
  if (!supabase) return null;
  const { data, error } = await supabase.auth.getSession();
  if (error) throw error;
  if (!data.session) return null;
  setToken(data.session.access_token, data.session.refresh_token);
  return {
    id: data.session.user.id,
    email: data.session.user.email ?? "",
    full_name: (data.session.user.user_metadata?.full_name as string | undefined) ?? null,
    avatar_url: (data.session.user.user_metadata?.avatar_url as string | undefined)
      ?? (data.session.user.user_metadata?.picture as string | undefined)
      ?? null,
  };
}

const NATIVE_OAUTH_REDIRECT = "com.smartspend.ai://auth/callback";
let nativeOAuthListenerReady: Promise<void> | null = null;

async function ensureNativeOAuthCallbackListener(): Promise<void> {
  if (!Capacitor.isNativePlatform()) return;
  if (!nativeOAuthListenerReady) {
    nativeOAuthListenerReady = App.addListener("appUrlOpen", async ({ url }) => {
      let callback: URL;
      try {
        callback = new URL(url);
      } catch {
        return;
      }
      if (
        callback.protocol !== "com.smartspend.ai:" ||
        callback.hostname !== "auth" ||
        callback.pathname !== "/callback"
      ) return;

      try {
        const providerError = callback.searchParams.get("error_description") ??
          callback.searchParams.get("error");
        if (providerError) throw new Error(providerError);
        const code = callback.searchParams.get("code");
        if (code) {
          const { error } = await supabase!.auth.exchangeCodeForSession(code);
          if (error) throw error;
        } else {
          // Some Supabase/provider configurations can return an implicit-flow
          // token pair in the URL fragment instead of a PKCE code.
          const fragment = new URLSearchParams(callback.hash.replace(/^#/, ""));
          const access_token = fragment.get("access_token") ?? callback.searchParams.get("access_token");
          const refresh_token = fragment.get("refresh_token") ?? callback.searchParams.get("refresh_token");
          if (!access_token || !refresh_token) {
            throw new Error("Google sign-in returned no authorization code or session tokens. Check the Supabase redirect URL and OAuth flow settings.");
          }
          const { error } = await supabase!.auth.setSession({ access_token, refresh_token });
          if (error) throw error;
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : "Google sign-in could not be completed.";
        window.dispatchEvent(new CustomEvent("smartspend:oauth-error", { detail: message }));
      } finally {
        await Browser.close().catch(() => undefined);
      }
    }).then(() => undefined).catch((error) => {
      nativeOAuthListenerReady = null;
      throw error;
    });
  }
  await nativeOAuthListenerReady;
}

export async function signInWithGoogle() {
  if (!supabase)
    throw new Error(
      "Configure VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY first.",
    );

  const isNative = Capacitor.isNativePlatform();
  if (isNative) await ensureNativeOAuthCallbackListener();

  // Use the verified production callback for all public Vercel aliases so
  // Supabase's redirect allow-list cannot vary with the alias the user opened.
  // Local development retains its local origin; Android uses the app URI below.
  const webRedirect = import.meta.env.DEV
    ? new URL(window.location.href)
    : new URL("https://smartspend-website-richardgracious.vercel.app/app/");
  webRedirect.search = "";
  webRedirect.hash = "";

  const { data, error } = await supabase.auth.signInWithOAuth({
    provider: "google",
    options: {
      redirectTo: isNative ? NATIVE_OAUTH_REDIRECT : webRedirect.toString(),
      skipBrowserRedirect: isNative,
      queryParams: { access_type: "offline", prompt: "consent" },
    },
  });
  if (error) throw error;

  if (isNative) {
    if (!data.url) throw new Error("Supabase did not return the Google sign-in URL.");
    await Browser.open({ url: data.url });
  }
}

if (supabase) {
  supabase.auth.onAuthStateChange((_event, session) => {
    setToken(session?.access_token ?? null, session?.refresh_token ?? null);
  });
}


/** Remove the old push-only worker and browser subscription left by earlier releases. */
export async function removeLegacyPushServiceWorker(): Promise<void> {
  if (!("serviceWorker" in navigator)) return;
  try {
    const registrations = await navigator.serviceWorker.getRegistrations();
    await Promise.all(registrations.map(async (registration) => {
      const worker = registration.active ?? registration.waiting ?? registration.installing;
      if (!worker) return;
      let script: URL;
      try { script = new URL(worker.scriptURL); } catch { return; }
      if (script.origin !== window.location.origin || script.pathname !== "/sw.js") return;
      const subscription = await registration.pushManager?.getSubscription().catch(() => null);
      if (subscription) await subscription.unsubscribe().catch(() => false);
      await registration.unregister();
    }));
  } catch {
    // Cleanup is best-effort and must never block sign-in or dashboard loading.
  }
}
