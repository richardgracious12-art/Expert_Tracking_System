import { TransactionTable } from "./features/transactions/TransactionTable";
import { DashboardInsights } from "./features/dashboard/DashboardInsights";
import { selectVisibleTransactions, selectPeriodTransactions, selectDashboardTotals } from "./features/dashboard/dashboardSelectors";
import { formatMoney } from "./shared/formatters";
import { useFinancialData } from "./features/financial/useFinancialData";
import { EmptyState as Empty } from "./shared/EmptyState";
import { FormEvent, ReactNode, Suspense, lazy, useEffect, useMemo, useRef, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";

const AdvancedFeatures = lazy(() => import("./features/AdvancedFeatures"));
const PreferencesPanel = lazy(() => import("./features/PreferencesPanel"));
const PersonalFinancialAssistant = lazy(() =>
  import("./features/assistant/PersonalFinancialAssistant").then((module) => ({
    default: module.PersonalFinancialAssistant,
  })),
);
const ReportsWorkspace = lazy(() =>
  import("./features/reports/ReportsWorkspace").then((module) => ({
    default: module.ReportsWorkspace,
  })),
);
const FinancialIntelligenceWorkspace = lazy(() =>
  import("./features/intelligence/FinancialIntelligenceWorkspace").then((module) => ({
    default: module.FinancialIntelligenceWorkspace,
  })),
);
const FinancialWorkspace = lazy(() =>
  import("./features/financial/FinancialWorkspace").then((module) => ({
    default: module.FinancialWorkspace,
  })),
);
const DraftsWorkspace = lazy(() => import("./features/DraftsWorkspace"));
const PeopleSettlementsWorkspace = lazy(() =>
  import("./features/people/PeopleSettlementsWorkspace").then((module) => ({
    default: module.PeopleSettlementsWorkspace,
  })),
);
import {
  ArrowDownLeft,
  ArrowLeftRight,
  ArrowUpRight,
  Archive,
  Bell,
  CircleHelp,
  CreditCard,
  LayoutDashboard,
  LogOut,
  Plus,
  Pencil,
  Search,
  Settings,
  Sparkles,
  Tags,
  Wallet,
  X,
  Menu,
  Trash2,
  Target,
  Repeat,
  ReceiptText,
  Users,
  ShoppingBag,
} from "lucide-react";
import {
  api,
  getToken,
  setToken,
  removeLegacyPushServiceWorker,
  supabase,
  signInWithGoogle,
  signInWithPassword,
  signUpWithPassword,
  establishBackendSession,
  Account,
  Category,
  Transaction,
  User,
} from "./api/client";

type Tab = "overview" | "transactions" | "drafts" | "accounts" | "categories" | "budgets" | "goals" | "recurring" | "receipts" | "notifications" | "people" | "reports" | "intelligence" | "assistant" | "advanced";
const money = formatMoney;

export function ProfileAvatar({ user, className }: { user: User; className: string }) {
  const [imageFailed, setImageFailed] = useState(false);
  const avatarUrl = user.avatar_url || localStorage.getItem(`smartspend_profile_avatar_${user.id}`);
  const label = (user.full_name || user.email || "U").trim().charAt(0).toUpperCase() || "U";

  useEffect(() => {
    setImageFailed(false);
  }, [avatarUrl]);

  return (
    <div className={className}>
      {avatarUrl && !imageFailed ? (
        <img
          src={avatarUrl}
          alt={user.full_name ? `${user.full_name} profile photo` : "Profile photo"}
          onError={() => setImageFailed(true)}
        />
      ) : label}
    </div>
  );
}

function App() {
  const reduceMotion = useReducedMotion();
  const [user, setUser] = useState<User | null>(null),
    [tab, setTab] = useState<Tab>("overview"),
    [visitedTabs, setVisitedTabs] = useState<Set<Tab>>(() => new Set<Tab>(["overview"])),
    [dashboardPeriod, setDashboardPeriod] = useState<"week" | "month" | "quarter" | "year">("month"),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [query, setQuery] = useState(""),
    [transactionFilter, setTransactionFilter] = useState<"all" | "income" | "expense" | "transfer">("all"),
    [modal, setModal] = useState<"transaction" | "account" | "category" | null>(
      null,
    ),
    [editingTransaction, setEditingTransaction] = useState<Transaction | null>(
      null,
    ),
    [editingAccount, setEditingAccount] = useState<Account | null>(null),
    [editingCategory, setEditingCategory] = useState<Category | null>(null),
    [mobileNav, setMobileNav] = useState(false),
    [preferencesOpen, setPreferencesOpen] = useState(false),
    [authMode, setAuthMode] = useState<
      "login" | "register" | "forgot" | "reset"
    >(() =>
      new URLSearchParams(window.location.search).has("token") ||
      new URLSearchParams(window.location.hash.slice(1)).get("type") === "recovery"
        ? "reset"
        : "login",
    );
  const {
    accounts, categories, transactions, budgets, goals, refresh,
    isInitialLoading: financialDataLoading,
    clearFinancialData,
  } = useFinancialData();

  const syncProfileFromDatabase = (candidate: User) => {
    void api.profile().then(async (profile) => {
      if (profile.user_id !== candidate.id) return;
      const localAvatar = localStorage.getItem("smartspend_profile_avatar_" + candidate.id);
      const legacyAvatar = candidate.avatar_url || localAvatar;
      let avatarUrl = profile.avatar_url || legacyAvatar || null;
      const supabaseBase = (import.meta.env.VITE_SUPABASE_URL as string | undefined)?.replace(/\/$/, "");
      const legacyStoragePrefix = supabaseBase
        ? supabaseBase + "/storage/v1/object/public/avatars/" + candidate.id + "/"
        : "";
      if (!profile.avatar_url && legacyStoragePrefix && legacyAvatar?.startsWith(legacyStoragePrefix)) {
        const saved = await api.updateProfile({ avatar_url: legacyAvatar }).catch(() => null);
        avatarUrl = saved?.avatar_url || legacyAvatar;
      }
      setUser((current) => current?.id === candidate.id
        ? { ...current, full_name: profile.full_name ?? current.full_name, avatar_url: avatarUrl }
        : current);
    }).catch(() => undefined);
  };
  useEffect(() => {
    setVisitedTabs((previous) => {
      if (previous.has(tab)) return previous;
      const next = new Set(previous);
      next.add(tab);
      return next;
    });
  }, [tab]);

  useEffect(() => {
    void removeLegacyPushServiceWorker();
    let active = true;
    const initialise = async () => {
      try {
        // If there's an OAuth callback hash in the URL, let onAuthStateChange handle it.
        const hash = window.location.hash;
        const isOAuthCallback = hash.includes("access_token") || hash.includes("error_description");
        const isPasswordRecovery =
          new URLSearchParams(hash.slice(1)).get("type") === "recovery";
        if (isOAuthCallback && !isPasswordRecovery) {
          // onAuthStateChange will fire SIGNED_IN and set loading=false.
          // Fallback: if it doesn't fire within 5s, stop loading.
          setTimeout(() => { if (active) setLoading(false); }, 5000);
          return;
        }
        if (supabase && !isPasswordRecovery) {
          const authenticatedUser = await establishBackendSession();
          if (active && authenticatedUser) {
            setUser(authenticatedUser);
            syncProfileFromDatabase(authenticatedUser);
            setLoading(false);
            void refresh().catch(() => setNotice("Some financial data could not be loaded. Please try refreshing."));
          } else if (active) {
            setToken(null);
            setUser(null);
          }
        } else if (!supabase && getToken()) {
          const existingUser = await api.me();
          if (active) {
            setUser(existingUser);
            setLoading(false);
            void refresh().catch(() => setNotice("Some financial data could not be loaded. Please try refreshing."));
          }
        }
      } catch (cause) {
        setToken(null);
        clearFinancialData();
        if (active) {
          setUser(null);
          const params = new URLSearchParams(window.location.search);
          const callbackError = params.get("error_description") || params.get("error");
          if (callbackError) setError(callbackError);
          else if (params.has("code")) {
            setError(cause instanceof Error
              ? "Google sign-in could not be completed: " + cause.message
              : "Google sign-in could not be completed. Please try again.");
          }
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void initialise();
    const subscription = supabase?.auth.onAuthStateChange((event, session) => {
      if (event === "SIGNED_OUT") {
        setToken(null);
        setUser(null);
        clearFinancialData();
      } else if (event === "SIGNED_IN" && session) {
        clearFinancialData();
        setToken(session.access_token, session.refresh_token ?? null);
        const u = session.user;
        const authUser = {
          id: u.id,
          email: u.email ?? "",
          full_name: (u.user_metadata?.full_name as string | undefined) ?? null,
          avatar_url: (u.user_metadata?.avatar_url as string | undefined)
            ?? (u.user_metadata?.picture as string | undefined)
            ?? null,
        };
        setUser(authUser);
        syncProfileFromDatabase(authUser);
        setLoading(false);
        void refresh().catch(() => setNotice("Some financial data could not be loaded. Please try refreshing."));
      } else if (event === "TOKEN_REFRESHED" && session) {
        setToken(session.access_token, session.refresh_token ?? null);
      }
    }).data.subscription;
    const handleOAuthError = (event: Event) => {
      const message = (event as CustomEvent<string>).detail;
      setError(message || "Google sign-in could not be completed. Please try again.");
      setLoading(false);
    };
    window.addEventListener("smartspend:oauth-error", handleOAuthError);
    return () => {
      active = false;
      subscription?.unsubscribe();
      window.removeEventListener("smartspend:oauth-error", handleOAuthError);
    };
  }, []);
  const filtered = useMemo(
    () => selectVisibleTransactions(transactions, query, transactionFilter),
    [transactions, query, transactionFilter],
  );
  const periodTransactions = useMemo(
    () => selectPeriodTransactions(transactions, dashboardPeriod),
    [transactions, dashboardPeriod],
  );
  const { totalBalance: total, income, expense, netCashFlow } = useMemo(
    () => selectDashboardTotals(accounts, periodTransactions),
    [accounts, periodTransactions],
  );
  async function auth(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setNotice("");
    const f = new FormData(e.currentTarget);
    try {
      if (authMode === "forgot") {
        const result = await api.requestPasswordReset(String(f.get("email")));
        setNotice(result.message);
        setAuthMode("login");
        return;
      }
      if (authMode === "reset") {
        const token =
          new URLSearchParams(window.location.search).get("token") || "";
        const result = await api.confirmPasswordReset(
          token,
          String(f.get("password")),
        );
        setNotice(result.message);
        window.history.replaceState({}, "", window.location.pathname);
        setAuthMode("login");
        return;
      }
      if (authMode === "login") {
        const authenticatedUser = await signInWithPassword(
          String(f.get("email")),
          String(f.get("password")),
        );
        setUser(authenticatedUser);
        syncProfileFromDatabase(authenticatedUser);
      } else {
        const result = await signUpWithPassword(
          String(f.get("email")),
          String(f.get("password")),
          String(f.get("name")),
        );
        if (!result.user) {
          setNotice(result.message);
          setAuthMode("login");
          return;
        }
        setUser(result.user);
        syncProfileFromDatabase(result.user);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    }
  }
  async function signOut() {
    await api.logout().catch(() => undefined);
    await supabase?.auth.signOut();
    setToken(null);
    setUser(null);
    clearFinancialData();
  }
  if (loading)
    return (
      <div className="loading-screen">
        <div className="brand-mark"><img className="brand-logo-image" src="/smartspend-favicon.png" srcSet="/smartspend-logo-64.webp 64w, /smartspend-logo-128.webp 128w, /smartspend-logo-256.webp 256w, /smartspend-logo-512.webp 512w" sizes="64px" width="512" height="512" decoding="async" loading="eager" ref={(element) => { if (element) element.setAttribute("fetchpriority", "high"); }} alt="SmartSpend AI" /></div>
        <span>Preparing your finances…</span>
      </div>
    );
  if (!user)
    return (
      <div className="auth-shell">
        <div className="auth-visual">
          <div className="brand">
            <span className="brand-mark"><img className="brand-logo-image" src="/smartspend-favicon.png" srcSet="/smartspend-logo-64.webp 64w, /smartspend-logo-128.webp 128w, /smartspend-logo-256.webp 256w, /smartspend-logo-512.webp 512w" sizes="64px" width="512" height="512" decoding="async" alt="" /></span>{" "}
            smartspend<span className="brand-ai">AI</span>
          </div>
          <div className="auth-copy">
            <div className="eyebrow">
              <Sparkles size={14} /> CLARITY FOR EVERY RUPEE
            </div>
            <h1>
              Your money,
              <br />
              <em>more mindful.</em>
            </h1>
            <p>
              A calmer way to understand your spending, stay organised and make
              confident decisions with your money.
            </p>
            <div className="auth-stats">
              <div>
                <b>One clear view</b>
                <span>All your accounts together</span>
              </div>
              <div>
                <b>Built around you</b>
                <span>Your data stays yours</span>
              </div>
            </div>
          </div>
          <div className="auth-foot">
            SMARTSPEND AI · PERSONAL FINANCE, SIMPLIFIED
          </div>
        </div>
        <div className="auth-form-wrap">
          <form className="auth-form" onSubmit={auth}>
            <div className="mobile-brand">
              <span className="brand-mark"><img className="brand-logo-image" src="/smartspend-favicon.png" srcSet="/smartspend-logo-64.webp 64w, /smartspend-logo-128.webp 128w, /smartspend-logo-256.webp 256w, /smartspend-logo-512.webp 512w" sizes="64px" width="512" height="512" decoding="async" alt="" /></span>{" "}
              smartspend<span className="brand-ai">AI</span>
            </div>
            <span className="eyebrow">
              {authMode === "login"
                ? "WELCOME BACK"
                : authMode === "register"
                  ? "WELCOME ABOARD"
                  : authMode === "forgot"
                    ? "ACCOUNT RECOVERY"
                    : "SECURE YOUR ACCOUNT"}
            </span>
            <h2>
              {authMode === "login"
                ? "Sign in to your space"
                : authMode === "register"
                  ? "Create your account"
                  : authMode === "forgot"
                    ? "Reset your password"
                    : "Choose a new password"}
            </h2>
            <p className="muted">
              {authMode === "login"
                ? "Pick up right where you left off."
                : authMode === "register"
                  ? "Start building a clearer picture of your money."
                  : authMode === "forgot"
                    ? "We’ll send a secure, one-time reset link if the account exists."
                    : "Use at least 10 characters for your new password."}
            </p>
            {authMode === "register" && (
              <label>
                Full name
                <input name="name" placeholder="Your name" required />
              </label>
            )}
            {authMode !== "reset" && (
              <label>
                Email address
                <input
                  name="email"
                  type="email"
                  placeholder="you@example.com"
                  required
                />
              </label>
            )}
            {(authMode === "login" ||
              authMode === "register" ||
              authMode === "reset") && (
              <label>
                {authMode === "reset" ? "New password" : "Password"}
                <input
                  name="password"
                  type="password"
                  minLength={authMode === "login" ? 1 : 10}
                  placeholder="••••••••••"
                  required
                />
              </label>
            )}
            {authMode === "login" && (
              <button
                className="forgot-link"
                type="button"
                onClick={() => {
                  setError("");
                  setNotice("");
                  setAuthMode("forgot");
                }}
              >
                Forgot password?
              </button>
            )}
            {notice && <div className="form-notice">{notice}</div>}
            {error && <div className="form-error">{error}</div>}
            <button className="primary-btn full" type="submit">
              {authMode === "login" ? "Sign in" : "Create account"}{" "}
              <ArrowUpRight size={17} />
            </button>
            {supabase && (authMode === "login" || authMode === "register") && (
              <button
                className="google-btn"
                type="button"
                onClick={async () => {
                  try {
                    await signInWithGoogle();
                  } catch (err) {
                    setError(
                      err instanceof Error
                        ? err.message
                        : "Google sign-in failed",
                    );
                  }
                }}
              >
                <span className="google-g">G</span> Continue with Google
              </button>
            )}
            <div className="auth-switch">
              {authMode === "login"
                ? "New to SmartSpend?"
                : authMode === "register"
                  ? "Already have an account?"
                  : "Remembered your password?"}{" "}
              <button
                type="button"
                onClick={() => {
                  setError("");
                  setNotice("");
                  setAuthMode(authMode === "login" ? "register" : "login");
                }}
              >
                {authMode === "login" ? "Create an account" : "Sign in"}
              </button>
            </div>
            <p className="tiny-note">
              Your account is protected with secure authentication.
            </p>
          </form>
        </div>
      </div>
    );
  const nav = [
    ["overview", "Overview", LayoutDashboard],
    ["transactions", "Transactions", ArrowLeftRight],
    ["drafts", "Saved drafts", Archive],
    ["accounts", "Accounts", Wallet],
    ["categories", "Categories", Tags],
    ["budgets", "Budgets", CreditCard],
    ["goals", "Savings goals", Target],
    ["recurring", "Recurring", Repeat],
    ["receipts", "Receipts", ReceiptText],
    ["notifications", "Notifications", Bell],
    ["people", "People & Settlements", Users],
    ["reports", "Reports & Import", ReceiptText],
    ["intelligence", "Forecast & Alerts", Sparkles],
    ["assistant", "Financial Assistant", CircleHelp],
    ["advanced", "Advanced tools", Sparkles],
  ] as const;
  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? "open" : ""}`}>
        <div className="brand">
          <span className="brand-mark"><img className="brand-logo-image" src="/smartspend-favicon.png" srcSet="/smartspend-logo-64.webp 64w, /smartspend-logo-128.webp 128w, /smartspend-logo-256.webp 256w, /smartspend-logo-512.webp 512w" sizes="64px" width="512" height="512" decoding="async" alt="" /></span>{" "}
          smartspend<span className="brand-ai">AI</span>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav>
          {nav.map(([id, label, Icon]) => (
            <button
              key={id}
              className={`nav-item ${tab === id ? "active" : ""}`}
              onClick={() => {
                setTab(id);
                setMobileNav(false);
              }}
            >
              <Icon size={18} />
              {label}
              {id === "transactions" && (
                <span className="nav-count">{transactions.length}</span>
              )}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <button
            className="help-card"
            type="button"
            onClick={() => {
              setTab("assistant");
              setMobileNav(false);
            }}
            aria-label="Open Financial Assistant"
          >
            <span className="help-icon">
              <Sparkles size={17} />
            </span>
            <b>Ask your Financial Assistant</b>
            <span>Get guidance on spending, budgets and goals.</span>
          </button>
          <button className="nav-item" onClick={() => setPreferencesOpen(true)}>
            <Settings size={18} /> Preferences
          </button>
          <div className="user-card">
            <ProfileAvatar user={user} className="avatar" />
            <div className="user-meta">
              <b>{user.full_name || "My account"}</b>
              <span>{user.email}</span>
            </div>
            <button className="icon-btn" onClick={signOut} title="Sign out">
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>
      {preferencesOpen && <Suspense fallback={null}><PreferencesPanel user={user} onClose={() => setPreferencesOpen(false)} onProfileUpdated={setUser} /></Suspense>}
      <main className="main-area">
        <header className="topbar">
          <button
            className="icon-btn mobile-menu"
            onClick={() => setMobileNav(!mobileNav)}
          >
            <Menu />
          </button>
          <div className="breadcrumb">
            Workspace <span>/</span> <b>{nav.find((n) => n[0] === tab)?.[1]}</b>
          </div>
          <div className="top-actions">
            <div className="api-pill">
              <i /> All systems operational
            </div>
            <button className="icon-btn" title="Notifications">
              <Bell size={18} />
            </button>
            <ProfileAvatar user={user} className="top-avatar" />
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">YOUR FINANCIAL OVERVIEW</div>
              <h1>
                {tab === "overview"
                  ? `Good day${user.full_name ? `, ${user.full_name.split(" ")[0]}` : ""}.`
                  : nav.find((n) => n[0] === tab)?.[1]}
              </h1>
              <p>
                {tab === "overview"
                  ? "Here’s what’s happening with your money."
                  : tab === "transactions"
                    ? "Every movement, thoughtfully organised."
                    : tab === "accounts"
                      ? "Keep all your money in one clear view."
                      : tab === "categories" ? "Make every transaction easier to understand." : `Manage your ${tab === "recurring" ? "scheduled payments" : tab === "goals" ? "savings targets" : tab}.`}
              </p>
            </div>
            {(["overview", "transactions", "accounts"].includes(tab)) && (
              <button
                className="primary-btn"
                onClick={() =>
                  setModal(tab === "accounts" ? "account" : "transaction")
                }
              >
                <Plus size={17} />{" "}
                {tab === "accounts" ? "Add account" : "Add transaction"}
              </button>
            )}
          </div>
          {financialDataLoading ? (
            <section className="panel workspace-loading" role="status" aria-live="polite">
              <span className="loading-spinner" />
              <div><b>Syncing your finances</b><p>Loading your accounts and transactions securely…</p></div>
            </section>
          ) : <>
          {(visitedTabs.has("reports") || tab === "reports") && <div hidden={tab !== "reports"}><Suspense fallback={<div className="workspace-loading">Loading reports…</div>}><ReportsWorkspace /></Suspense></div>}
          {(visitedTabs.has("intelligence") || tab === "intelligence") && <div hidden={tab !== "intelligence"}><Suspense fallback={<div className="workspace-loading">Loading insights…</div>}><FinancialIntelligenceWorkspace /></Suspense></div>}
          {(visitedTabs.has("assistant") || tab === "assistant") && <div hidden={tab !== "assistant"}><Suspense fallback={<div className="workspace-loading">Loading assistant…</div>}><PersonalFinancialAssistant /></Suspense></div>}
          {(visitedTabs.has("advanced") || tab === "advanced") && <div hidden={tab !== "advanced"}><Suspense fallback={<div className="workspace-loading">Loading advanced tools…</div>}><AdvancedFeatures /></Suspense></div>}
          {(visitedTabs.has("people") || tab === "people") && <div hidden={tab !== "people"}><Suspense fallback={<div className="workspace-loading">Loading people & settlements…</div>}><PeopleSettlementsWorkspace /></Suspense></div>}
          {(visitedTabs.has("drafts") || tab === "drafts") && <div hidden={tab !== "drafts"}><Suspense fallback={<div className="workspace-loading">Loading saved drafts.</div>}><DraftsWorkspace /></Suspense></div>}
          {(["budgets", "goals", "recurring", "receipts", "notifications"] as const).map((module) =>
            (visitedTabs.has(module) || tab === module) && (
              <div key={module} hidden={tab !== module}>
                <Suspense fallback={<div className="workspace-loading">Loading workspace…</div>}>
                  <FinancialWorkspace module={module} categories={categories} accounts={accounts} />
                </Suspense>
              </div>
            ),
          )}
          {tab === "overview" && (
            <>
              <div className="dashboard-period-bar">
                <div><span className="eyebrow">CASH FLOW</span><b>Financial snapshot</b></div>
                <label className="period-select">Period
                  <select value={dashboardPeriod} onChange={(e) => setDashboardPeriod(e.target.value as typeof dashboardPeriod)}>
                    <option value="week">Last 7 days</option>
                    <option value="month">This month</option>
                    <option value="quarter">This quarter</option>
                    <option value="year">This year</option>
                  </select>
                </label>
              </div>
              <div className="summary-grid stats-grid">
                <motion.div className="summary-card stats-card balance-card" initial={reduceMotion ? false : { opacity: 0, y: 22, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 105, damping: 17, mass: 0.8 }} whileHover={reduceMotion ? undefined : { y: -8, scale: 1.025, transition: { type: "spring", stiffness: 320, damping: 20 } }} whileTap={reduceMotion ? undefined : { scale: 0.985 }}>
                  <div className="stats-card-glow" />
                  <div className="card-top"><span>Total balance</span><span className="stats-icon"><Wallet size={19} /></span></div>
                  <div className="big-number">{money(total)}</div>
                  <div className="card-foot"><span className="positive-dot" /> Across {accounts.length} active account{accounts.length === 1 ? "" : "s"}</div>
                  <div className="stats-card-decoration" />
                </motion.div>
                <motion.div className="summary-card stats-card income-stats" initial={reduceMotion ? false : { opacity: 0, y: 22, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 105, damping: 17, mass: 0.8, delay: 0.07 }} whileHover={reduceMotion ? undefined : { y: -8, scale: 1.025, transition: { type: "spring", stiffness: 320, damping: 20 } }} whileTap={reduceMotion ? undefined : { scale: 0.985 }}>
                  <div className="card-top"><span>Income · selected period</span><span className="stats-icon green"><ArrowDownLeft size={19} /></span></div>
                  <div className="big-number">{money(income)}</div>
                  <div className="card-foot">{periodTransactions.filter((t) => t.transaction_type === "income").length} income entries</div>
                  <div className="stats-card-accent" />
                </motion.div>
                <motion.div className="summary-card stats-card expense-stats" initial={reduceMotion ? false : { opacity: 0, y: 22, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 105, damping: 17, mass: 0.8, delay: 0.14 }} whileHover={reduceMotion ? undefined : { y: -8, scale: 1.025, transition: { type: "spring", stiffness: 320, damping: 20 } }} whileTap={reduceMotion ? undefined : { scale: 0.985 }}>
                  <div className="card-top"><span>Expenses · selected period</span><span className="stats-icon orange"><ShoppingBag size={18} /></span></div>
                  <div className="big-number">{money(expense)}</div>
                  <div className="card-foot">{periodTransactions.filter((t) => t.transaction_type === "expense").length} expense entries</div>
                  <div className="stats-card-accent" />
                </motion.div>
                <motion.div className="summary-card stats-card cashflow-stats" initial={reduceMotion ? false : { opacity: 0, y: 22, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 105, damping: 17, mass: 0.8, delay: 0.21 }} whileHover={reduceMotion ? undefined : { y: -8, scale: 1.025, transition: { type: "spring", stiffness: 320, damping: 20 } }} whileTap={reduceMotion ? undefined : { scale: 0.985 }}>
                  <div className="card-top"><span>Net cash flow</span><span className="stats-icon blue"><ArrowLeftRight size={19} /></span></div>
                  <div className={`big-number ${netCashFlow < 0 ? "negative-number" : ""}`}>{money(netCashFlow)}</div>
                  <div className="card-foot">{netCashFlow >= 0 ? "Income is ahead of spending" : "Spending is above income"}</div>
                  <div className="stats-card-accent" />
                </motion.div>
              </div>
              <DashboardInsights transactions={periodTransactions} categories={categories} budgets={budgets} goals={goals} period={dashboardPeriod} />
              <div className="content-grid">
                <section className="panel transactions-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Recent transactions</h3>
                      <p>Your latest financial activity</p>
                    </div>
                    <button
                      className="text-btn"
                      onClick={() => setTab("transactions")}
                    >
                      View all <ArrowUpRight size={15} />
                    </button>
                  </div>
                  <TransactionTable
                    items={transactions.slice(0, 6)}
                    accounts={accounts}
                    categories={categories}
                  />
                </section>
                <section className="panel accounts-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Your accounts</h3>
                      <p>Where your money lives</p>
                    </div>
                    <button
                      className="icon-btn"
                      onClick={() => setModal("account")}
                    >
                      <Plus size={18} />
                    </button>
                  </div>
                  {accounts.length ? (
                    accounts.slice(0, 5).map((a) => (
                      <div className="account-row" key={a.id}>
                        <div className="account-symbol">
                          <CreditCard size={17} />
                        </div>
                        <div className="account-info">
                          <b>{a.name}</b>
                          <span>{a.account_type.replace("_", " ")}</span>
                        </div>
                        <strong>{money(Number(a.balance), a.currency)}</strong>
                      </div>
                    ))
                  ) : (
                    <Empty
                      title="No accounts yet"
                      detail="Add an account to start tracking your money."
                    />
                  )}
                  <button
                    className="secondary-btn full"
                    onClick={() => setTab("accounts")}
                  >
                    Manage accounts
                  </button>
                </section>
              </div>
            </>
          )}
          {tab === "transactions" && (
            <section className="panel full-panel">
              <div className="toolbar">
                <div className="search-box">
                  <Search size={17} />
                  <input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search transactions…"
                  />
                </div>
                <div className="transaction-tools">
                  <select aria-label="Filter transactions by type" value={transactionFilter} onChange={(e) => setTransactionFilter(e.target.value as typeof transactionFilter)}>
                    <option value="all">All activity</option>
                    <option value="income">Income</option>
                    <option value="expense">Expenses</option>
                    <option value="transfer">Transfers</option>
                  </select>
                  <span className="muted small">{filtered.length} transactions</span>
                </div>
              </div>
              <TransactionTable
                items={filtered}
                accounts={accounts}
                categories={categories}
                onDelete={async (id) => {
                  if (
                    confirm(
                      "Delete this transaction? Its balance impact will be reversed.",
                    )
                  ) {
                    await api.deleteTransaction(id);
                    await refresh();
                  }
                }}
                onEdit={(transaction) => setEditingTransaction(transaction)}
              />
            </section>
          )}
          {tab === "accounts" && (
            <>
            <section className="account-overview panel">
              <div><span className="eyebrow">ACCOUNT PORTFOLIO</span><h2>Money, all in one place</h2><p>{accounts.length} active account{accounts.length === 1 ? "" : "s"} · balances updated from your transactions</p></div>
              <div className="account-total"><small>COMBINED BALANCE</small><strong>{money(total)}</strong><span><i /> Securely synced</span></div>
            </section>
            <div className="accounts-grid">
              {accounts.map((a) => (
                <div className="panel account-card" key={a.id}>
                  <div className="account-card-head">
                    <div className="account-symbol large">
                      <CreditCard />
                    </div>
                    <span className="account-type">
                      {a.account_type.replace("_", " ")}
                    </span>
                  </div>
                  <h3>{a.name}</h3>
                  <div className="account-balance">
                    {money(Number(a.balance), a.currency)}
                  </div>
                  <div className="muted small">Available balance</div>
                  <button
                    className="secondary-btn full"
                    onClick={() => setEditingAccount(a)}
                  >
                    Edit account
                  </button>
                  <button
                    className="secondary-btn full"
                    onClick={async () => {
                      if (confirm(`Archive ${a.name}?`)) {
                        await api.archiveAccount(a.id);
                        await refresh();
                      }
                    }}
                  >
                    Archive account
                  </button>
                </div>
              ))}
              <button className="add-card" onClick={() => setModal("account")}>
                <span>
                  <Plus />
                </span>
                <b>Add an account</b>
                <small>Connect another place you keep money</small>
              </button>
            </div>
            </>
          )}
          {tab === "categories" && (
            <section className="panel full-panel">
              <div className="panel-heading">
                <div>
                  <h3>All categories</h3>
                  <p>Default and personal categories</p>
                </div>
                <button
                  className="primary-btn"
                  onClick={() => setModal("category")}
                >
                  <Plus size={17} /> Add category
                </button>
              </div>
              <div className="category-grid">
                {categories.map((c) => (
                  <div className="category-chip" key={c.id}>
                    <span
                      className="category-dot"
                      style={{ background: c.color || "#8a8fa3" }}
                    />
                    <div>
                      <b>{c.name}</b>
                      <small>
                        {c.type}
                        {c.is_system ? " · Default" : " · Personal"}
                      </small>
                    </div>
                    {!c.is_system && (
                      <div className="category-actions">
                        <button
                          className="icon-btn"
                          title="Edit category"
                          onClick={() => setEditingCategory(c)}
                        >
                          <Pencil size={13} />
                        </button>
                        <button
                          className="icon-btn danger"
                          title="Archive category"
                          onClick={async () => {
                            if (confirm(`Archive ${c.name}?`)) {
                              await api.archiveCategory(c.id);
                              await refresh();
                            }
                          }}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}
          </>}
        </div>
      </main>
      {editingAccount && (
        <Modal title="Edit account" onClose={() => setEditingAccount(null)}>
          <EditAccountForm
            account={editingAccount}
            onCancel={() => setEditingAccount(null)}
            onSave={async (data) => {
              await api.updateAccount(editingAccount.id, data);
              await refresh();
              setEditingAccount(null);
            }}
          />
        </Modal>
      )}
      {editingCategory && (
        <Modal title="Edit category" onClose={() => setEditingCategory(null)}>
          <EditCategoryForm
            category={editingCategory}
            onCancel={() => setEditingCategory(null)}
            onSave={async (data) => {
              await api.updateCategory(editingCategory.id, data);
              await refresh();
              setEditingCategory(null);
            }}
          />
        </Modal>
      )}
      {editingTransaction && (
        <Modal
          title="Edit transaction"
          onClose={() => setEditingTransaction(null)}
        >
          <EditTransactionForm
            transaction={editingTransaction}
            categories={categories}
            onCancel={() => setEditingTransaction(null)}
            onSave={async (data) => {
              await api.updateTransaction(editingTransaction.id, data);
              await refresh();
              setEditingTransaction(null);
            }}
          />
        </Modal>
      )}
      {modal && (
        <Modal
          title={
            modal === "transaction"
              ? "Add transaction"
              : modal === "account"
                ? "Add account"
                : "Create category"
          }
          onClose={() => setModal(null)}
        >
          <CreateForm
            type={modal}
            accounts={accounts}
            categories={categories}
            transactions={transactions}
            onCancel={() => setModal(null)}
            onSave={async (data) => {
              if (modal === "transaction")
                await api.createTransaction(data as Partial<Transaction>);
              if (modal === "account")
                await api.createAccount(data as Partial<Account>);
              if (modal === "category")
                await api.createCategory(data as Partial<Category>);
              await refresh();
              setModal(null);
            }}
          />
        </Modal>
      )}
    </div>
  );
}
function EditAccountForm({
  account,
  onSave,
  onCancel,
}: {
  account: Account;
  onSave: (data: Partial<Account>) => Promise<void>;
  onCancel: () => void;
}) {
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await onSave({
        name: String(f.get("name")),
        account_type: String(f.get("account_type")),
        currency: String(f.get("currency")),
        opening_balance: Number(f.get("opening_balance")),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update account");
    }
  }
  return (
    <form className="modal-form" onSubmit={submit}>
      <label>
        Account name
        <input name="name" defaultValue={account.name} required />
      </label>
      <div className="form-row">
        <label>
          Account type
          <select name="account_type" defaultValue={account.account_type}>
            <option value="cash">Cash</option>
            <option value="bank">Bank</option>
            <option value="wallet">Wallet</option>
            <option value="credit_card">Credit card</option>
            <option value="investment">Investment</option>
            <option value="other">Other</option>
          </select>
        </label>
        <label>
          Currency
          <select name="currency" defaultValue={account.currency}>
            <option>INR</option>
            <option>USD</option>
            <option>EUR</option>
            <option>GBP</option>
          </select>
        </label>
      </div>
      <label>
        Opening balance
        <input
          name="opening_balance"
          type="number"
          step="0.01"
          defaultValue={account.opening_balance}
        />
      </label>
      {error && <div className="form-error">{error}</div>}
      <div className="modal-actions">
        <button type="button" className="secondary-btn" onClick={onCancel}>
          Cancel
        </button>
        <button className="primary-btn">Save changes</button>
      </div>
    </form>
  );
}
function EditCategoryForm({
  category,
  onSave,
  onCancel,
}: {
  category: Category;
  onSave: (data: Partial<Category>) => Promise<void>;
  onCancel: () => void;
}) {
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await onSave({
        name: String(f.get("name")),
        type: String(f.get("type")) as "income" | "expense",
        icon: String(f.get("icon") || "") || null,
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to update category",
      );
    }
  }
  return (
    <form className="modal-form" onSubmit={submit}>
      <label>
        Category name
        <input name="name" defaultValue={category.name} required />
      </label>
      <label>
        Type
        <select name="type" defaultValue={category.type}>
          <option value="expense">Expense</option>
          <option value="income">Income</option>
        </select>
      </label>
      <label>
        Icon
        <input name="icon" defaultValue={category.icon || ""} />
      </label>
      {error && <div className="form-error">{error}</div>}
      <div className="modal-actions">
        <button type="button" className="secondary-btn" onClick={onCancel}>
          Cancel
        </button>
        <button className="primary-btn">Save changes</button>
      </div>
    </form>
  );
}
function EditTransactionForm({
  transaction,
  categories,
  onSave,
  onCancel,
}: {
  transaction: Transaction;
  categories: Category[];
  onSave: (data: Partial<Transaction>) => Promise<void>;
  onCancel: () => void;
}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const f = new FormData(e.currentTarget);
    try {
      await onSave({
        description: String(f.get("description")),
        amount: Number(f.get("amount")),
        date: String(f.get("date")),
        category_id: String(f.get("category_id") || "") || null,
        merchant: String(f.get("merchant") || "") || null,
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to update transaction",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="modal-form" onSubmit={submit}>
      <label>
        Description
        <input
          name="description"
          defaultValue={transaction.description}
          required
          maxLength={500}
        />
      </label>
      <div className="form-row">
        <label>
          Amount
          <input
            name="amount"
            type="number"
            min="0.01"
            step="0.01"
            defaultValue={transaction.amount}
            required
          />
        </label>
        <label>
          Date
          <input
            name="date"
            type="date"
            defaultValue={transaction.date.slice(0, 10)}
            required
          />
        </label>
      </div>
      <label>
        Category
        <select name="category_id" defaultValue={transaction.category_id || ""}>
          <option value="">No category</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} · {c.type}
            </option>
          ))}
        </select>
      </label>
      <label>
        Merchant
        <input name="merchant" defaultValue={transaction.merchant || ""} />
      </label>
      {error && <div className="form-error">{error}</div>}
      <div className="modal-actions">
        <button type="button" className="secondary-btn" onClick={onCancel}>
          Cancel
        </button>
        <button className="primary-btn" disabled={busy}>
          {busy ? "Saving…" : "Save changes"}
        </button>
      </div>
    </form>
  );
}
function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  return (
    <div
      className="modal-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="modal">
        <div className="modal-head">
          <h3>{title}</h3>
          <button className="icon-btn" onClick={onClose}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
function CreateForm({
  type,
  accounts,
  categories,
  transactions,
  onSave,
  onCancel,
}: {
  type: "transaction" | "account" | "category";
  accounts: Account[];
  categories: Category[];
  transactions: Transaction[];
  onSave: (data: Record<string, unknown>) => Promise<void>;
  onCancel: () => void;
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [transactionType, setTransactionType] = useState("expense"),
    [categoryId, setCategoryId] = useState(""),
    [suggestion, setSuggestion] = useState<{ category_id: string; category_name: string; confidence: number } | null>(null),
    [suggesting, setSuggesting] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  async function suggestCategory() {
    const form = formRef.current;
    if (!form || (transactionType !== "income" && transactionType !== "expense")) return;
    const f = new FormData(form);
    const description = String(f.get("description") || "").trim();
    if (!description) { setError("Enter a transaction description before requesting an AI suggestion."); return; }
    setSuggesting(true); setError("");
    try {
      const result = await api.predictCategory({ description, merchant: String(f.get("merchant") || "") || null, transaction_type: transactionType });
      setSuggestion(result); setCategoryId(result.category_id);
    } catch (err) { setError(err instanceof Error ? err.message : "AI categorization is unavailable"); }
    finally { setSuggesting(false); }
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const f = new FormData(e.currentTarget);
    let data: Record<string, unknown> = {};
    const submittedTransactionType = String(f.get("transaction_type") || "");
    if (type === "account")
      data = {
        name: f.get("name"),
        account_type: f.get("account_type"),
        currency: f.get("currency"),
        opening_balance: Number(f.get("opening_balance") || 0),
      };
    else if (type === "category")
      data = {
        name: f.get("name"),
        type: f.get("type"),
        icon: f.get("icon") || null,
      };
    else {
      const kind = String(f.get("transaction_type"));
      data = {
        description: f.get("description"),
        amount: Number(f.get("amount")),
        transaction_type: kind,
        date: f.get("date"),
        currency: f.get("currency"),
        category_id: f.get("category_id") || null,
        merchant: f.get("merchant") || null,
        account_id: kind === "transfer" ? null : f.get("account_id"),
        source_account_id:
          kind === "transfer" ? f.get("source_account_id") : null,
        dest_account_id: kind === "transfer" ? f.get("dest_account_id") : null,
        original_transaction_id:
          kind === "refund" ? f.get("original_transaction_id") : null,
      };
    }
    try {
      if (type === "transaction" && submittedTransactionType === "person_transfer") {
        await api.createPeopleMoneyItem({
          person_name: String(f.get("person_name") || "").trim(),
          person_contact: String(f.get("person_contact") || "").trim() || null,
          kind: "transfer",
          amount: Number(f.get("amount")),
          currency: String(f.get("currency") || "INR"),
          transaction_date: String(f.get("date")),
          due_date: null,
          purpose: String(f.get("purpose") || "").trim(),
        });
        onCancel();
        return;
      }
      await onSave(data);
      if (type === "transaction" && suggestion && (submittedTransactionType === "income" || submittedTransactionType === "expense") && categoryId && categoryId !== suggestion.category_id) {
        try {
          await api.submitCategoryFeedback({ description: String(f.get("description") || ""), merchant: String(f.get("merchant") || "") || null, transaction_type: submittedTransactionType as "income" | "expense", predicted_category_id: suggestion.category_id, corrected_category_id: categoryId, amount: Number(f.get("amount")) });
        } catch {
          // The transaction is already saved; optional training feedback must not report a save failure.
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form ref={formRef} className="modal-form" onSubmit={submit}>
      {type === "account" ? (
        <>
          <label>
            Account name
            <input
              name="name"
              placeholder="e.g. Main savings"
              required
              maxLength={100}
            />
          </label>
          <div className="form-row">
            <label>
              Account type
              <select name="account_type">
                <option value="cash">Cash</option>
                <option value="bank">Bank</option>
                <option value="wallet">Wallet</option>
                <option value="credit_card">Credit card</option>
                <option value="investment">Investment</option>
                <option value="other">Other</option>
              </select>
            </label>
            <label>
              Currency
              <select name="currency">
                <option>INR</option>
                <option>USD</option>
                <option>EUR</option>
                <option>GBP</option>
              </select>
            </label>
          </div>
          <label>
            Opening balance
            <input
              name="opening_balance"
              type="number"
              step="0.01"
              defaultValue="0"
            />
          </label>
        </>
      ) : type === "category" ? (
        <>
          <label>
            Category name
            <input name="name" placeholder="e.g. Books" required />
          </label>
          <label>
            Type
            <select name="type">
              <option value="expense">Expense</option>
              <option value="income">Income</option>
            </select>
          </label>
          <label>
            Icon (optional)
            <input name="icon" placeholder="📚" maxLength={10} />
          </label>
        </>
      ) : (
        <>
          <div className="form-row">
            <label>
              Type
              <select
                name="transaction_type"
                value={transactionType}
                onChange={(e) => { setTransactionType(e.target.value); setCategoryId(""); setSuggestion(null); }}
              >
                <option value="expense">Expense</option>
                <option value="income">Income</option>
                <option value="transfer">Transfer between my accounts</option>
                <option value="person_transfer">Transfer to a person</option>
                <option value="refund">Refund</option>
              </select>
            </label>
            <label>
              Amount
              <input
                name="amount"
                type="number"
                min="0.01"
                step="0.01"
                required
                placeholder="0.00"
              />
            </label>
          </div>
          <label>
            Description
            <input
              name="description"
              placeholder="What was this for?"
              required
            />
          </label>
          {(transactionType === "income" || transactionType === "expense") && <div className="ai-suggestion-actions"><button type="button" className="secondary-btn" onClick={suggestCategory} disabled={suggesting}>{suggesting ? "Analysing…" : "✦ Suggest category with AI"}</button>{suggestion && <small>Suggested: {suggestion.category_name} · {(suggestion.confidence * 100).toFixed(0)}% confidence · Select another category to correct it.</small>}</div>}
          <div className="form-row">
            <label>
              Date
              <input
                name="date"
                type="date"
                defaultValue={new Date().toISOString().slice(0, 10)}
                required
              />
            </label>
            <label>
              Currency
              <select name="currency">
                <option>INR</option>
                <option>USD</option>
                <option>EUR</option>
                <option>GBP</option>
              </select>
            </label>
          </div>
          {transactionType === "person_transfer" ? (
            <>
              <label>
                Person&apos;s name
                <input name="person_name" placeholder="e.g. Rahul" required maxLength={120} />
              </label>
              <label>
                Contact (optional)
                <input name="person_contact" placeholder="Phone number or email" maxLength={160} />
              </label>
              <label>
                Purpose / notes
                <input name="purpose" placeholder="e.g. Shared dinner or cab fare" maxLength={500} />
              </label>
            </>
          ) : transactionType === "transfer" ? (
            <div className="form-row">
              <label>
                From account
                <select name="source_account_id" required>
                  <option value="">Choose source</option>
                  {accounts.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                To account
                <select name="dest_account_id" required>
                  <option value="">Choose destination</option>
                  {accounts.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          ) : (
            <label>
              Account
              <select name="account_id" required>
                <option value="">Choose account</option>
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {transactionType === "refund" && (
            <label>
              Original expense
              <select name="original_transaction_id" required>
                <option value="">Choose expense</option>
                {transactions
                  .filter((t) => t.transaction_type === "expense")
                  .map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.description} · {money(Number(t.amount), t.currency)}
                    </option>
                  ))}
              </select>
            </label>
          )}
          {transactionType !== "person_transfer" && <>
          <label>
            Category
            <select name="category_id" value={categoryId} onChange={(event) => setCategoryId(event.target.value)}>
              <option value="">No category</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} · {c.type}
                </option>
              ))}
            </select>
          </label>
          <label>
            Merchant (optional)
            <input name="merchant" placeholder="Merchant or payee" />
          </label>
          </>}
        </>
      )}
      {error && <div className="form-error">{error}</div>}
      <div className="modal-actions">
        <button type="button" className="secondary-btn" onClick={onCancel}>
          Cancel
        </button>
        <button className="primary-btn" disabled={busy}>
          {busy ? "Saving…" : "Save"}
        </button>
      </div>
    </form>
  );
}
export default App;
