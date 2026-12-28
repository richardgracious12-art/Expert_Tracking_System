import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Alert, Platform, Pressable, RefreshControl, ScrollView, StatusBar, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import * as ImagePicker from 'expo-image-picker';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { api, type Account, type Budget, type Category, type Goal, type Notification, type Transaction, signIn, signUp, supabase, uploadReceipt } from './api';

type Tab = 'home' | 'activity' | 'add' | 'insights' | 'budgets' | 'more';
const money = (value: number, currency = 'INR') => new Intl.NumberFormat('en-IN', { style: 'currency', currency, maximumFractionDigits: 2 }).format(Number(value || 0));
const today = () => new Date().toISOString().slice(0, 10);

export default function App() {
  const [sessionReady, setSessionReady] = useState(false);
  const [signedIn, setSignedIn] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [registerMode, setRegisterMode] = useState(false);
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<Tab>('home');
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [refreshing, setRefreshing] = useState(false);
  const [kind, setKind] = useState<'expense' | 'income'>('expense');
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [accountId, setAccountId] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [aiSuggestion, setAiSuggestion] = useState<{ category_id: string; category_name: string; confidence: number } | null>(null);
  const [error, setError] = useState('');
  const [forecast, setForecast] = useState<{ available: boolean; reason?: string; forecast?: Array<{ month: string; estimated_expense_minor: number; lower_minor: number; upper_minor: number }> } | null>(null);
  const [anomalyCount, setAnomalyCount] = useState<number | null>(null);
  const [assistantQuestion, setAssistantQuestion] = useState('');
  const [assistantMessages, setAssistantMessages] = useState<Array<{ role: 'user' | 'assistant'; text: string }>>([
    { role: 'assistant', text: 'Hi! I am SpendMate, your personal financial assistant. Ask me about your spending, income, budgets, savings, or financial trends. Iam here to help you make smarter financial decisions!' },
  ]);
  const [assistantBusy, setAssistantBusy] = useState(false);
  const [voiceTranscript, setVoiceTranscript] = useState('');
  const [voicePreview, setVoicePreview] = useState<{ amount: number; transaction_type: 'income' | 'expense'; date: string; category_name: string | null; description: string } | null>(null);
  const [offlineDrafts, setOfflineDrafts] = useState<Array<{ id: string; description: string; amount: number; transaction_type: 'income' | 'expense'; date: string; account_id: string; category_id?: string; currency: string }>>([]);

  const load = useCallback(async () => {
    const [a, c, t, b, g, n] = await Promise.all([api.accounts(), api.categories(), api.transactions(), api.budgets(), api.goals(), api.notifications()]);
    setAccounts(a.accounts || []); setCategories(c.categories || []); setTransactions(t.transactions || []); setBudgets(b.budgets || []); setGoals(g.goals || []); setNotifications(n.notifications || []);
    setAccountId(current => current || a.accounts?.[0]?.id || '');
    const savedDrafts = await AsyncStorage.getItem('smartspend_offline_drafts');
    setOfflineDrafts(savedDrafts ? JSON.parse(savedDrafts) : []);
    try {
      const [f, a] = await Promise.all([api.financialForecast(3), api.unusualActivity(30)]);
      setForecast(f);
      setAnomalyCount(a.available ? a.anomalies.length : null);
    } catch { setForecast(null); setAnomalyCount(null); }
  }, []);

  useEffect(() => {
    let alive = true;
    (async () => {
      if (!supabase) { setSessionReady(true); return; }
      const { data } = await supabase.auth.getSession();
      if (alive && data.session) {
        try { await load(); if (alive) setSignedIn(true); }
        catch { if (alive) setSignedIn(false); }
      }
      if (alive) setSessionReady(true);
    })();
    const { data: listener } = supabase?.auth.onAuthStateChange((_event, session) => {
      if (!session) { setSignedIn(false); setAccounts([]); setTransactions([]); }
    }) || { data: { subscription: { unsubscribe: () => undefined } } };
    return () => { alive = false; listener.subscription.unsubscribe(); };
  }, [load]);

  const refresh = useCallback(async () => { setRefreshing(true); try { await load(); } catch (e) { Alert.alert('Could not refresh', (e as Error).message); } finally { setRefreshing(false); } }, [load]);
  const totalBalance = useMemo(() => accounts.reduce((sum, item) => sum + Number(item.balance || 0), 0), [accounts]);
  const monthTransactions = transactions.filter(t => t.date?.slice(0, 7) === today().slice(0, 7));
  const monthIncome = monthTransactions.filter(t => t.transaction_type === 'income').reduce((s, t) => s + Number(t.amount), 0);
  const monthExpense = monthTransactions.filter(t => t.transaction_type === 'expense').reduce((s, t) => s + Number(t.amount), 0);

  async function authenticate() {
    setError(''); setBusy(true);
    try {
      if (registerMode) {
        const result = await signUp(email, password, fullName);
        if (!result) { Alert.alert('Check your email', 'Confirm your email address, then return here and sign in.'); setRegisterMode(false); }
        else { await load(); setSignedIn(true); }
      } else { await signIn(email, password); await load(); setSignedIn(true); }
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function suggestCategory() {
    if (!description.trim()) { Alert.alert('Description required', 'Enter a transaction description before asking AI to suggest a category.'); return; }
    setBusy(true);
    try { const result = await api.predictCategory({ description: description.trim(), transaction_type: kind }); setAiSuggestion(result); setCategoryId(result.category_id); Alert.alert('AI category suggestion', `${result.category_name} · ${(result.confidence * 100).toFixed(0)}% confidence. You can still choose another category.`); }
    catch (e) { Alert.alert('AI suggestion unavailable', (e as Error).message); }
    finally { setBusy(false); }
  }

  async function saveTransaction() {
    const value = Number(amount);
    if (!Number.isFinite(value) || value <= 0) { Alert.alert('Check amount', 'Enter an amount greater than zero.'); return; }
    if (!accountId) { Alert.alert('Account required', 'Create an account in the web app first.'); return; }
    setBusy(true);
    try {
      const selectedAccount = accounts.find(a => a.id === accountId);
      await api.addTransaction({ description: description.trim() || (kind === 'expense' ? 'Expense' : 'Income'), amount: value, transaction_type: kind, date: today(), account_id: accountId, category_id: categoryId || undefined, currency: selectedAccount?.currency || 'INR' });
      if (aiSuggestion && categoryId && categoryId !== aiSuggestion.category_id) { try { await api.submitCategoryFeedback({ description: description.trim(), transaction_type: kind, predicted_category_id: aiSuggestion.category_id, corrected_category_id: categoryId, amount: value }); } catch { /* Optional feedback must not undo a successfully saved transaction. */ } }
      setAmount(''); setDescription(''); setCategoryId(''); setAiSuggestion(null); await load(); setTab('activity'); Alert.alert('Saved', 'Your transaction has been added.');
    } catch (e) {
      const message = (e as Error).message || 'Unknown error';
      if (!(e instanceof TypeError) && !/network|fetch failed|unavailable|timed out/i.test(message)) { Alert.alert('Could not save transaction', message); return; }
      const selectedAccount = accounts.find(a => a.id === accountId);
      const draft = { id: `${Date.now()}`, description: description.trim() || (kind === 'expense' ? 'Expense' : 'Income'), amount: value, transaction_type: kind, date: today(), account_id: accountId, category_id: categoryId || undefined, currency: selectedAccount?.currency || 'INR' } as const;
      const next = [...offlineDrafts, draft]; setOfflineDrafts(next); await AsyncStorage.setItem('smartspend_offline_drafts', JSON.stringify(next));
      Alert.alert('Saved as an offline draft', `The server could not be reached. Your entry is stored on this device. Before retrying, check the web app to ensure it was not already saved. Details: ${(e as Error).message}`);
    }
    finally { setBusy(false); }
  }

  async function askFinancialAssistant() {
    const prompt = assistantQuestion.trim();
    if (prompt.length < 2 || assistantBusy) return;
    setAssistantBusy(true);
    try {
      const history = assistantMessages.slice(-10);
      setAssistantMessages(current => [...current, { role: 'user', text: prompt }]);
      const result = await api.askAssistant(prompt, history);
      setAssistantMessages(current => [...current, { role: 'assistant', text: result.answer }]);
      setAssistantQuestion('');
    } catch (e) {
      setAssistantMessages(current => [...current, { role: 'assistant', text: (e as Error).message || 'Could not analyse your data.' }]);
    }
    finally { setAssistantBusy(false); }
  }

  async function captureReceipt() {
    const permission = await ImagePicker.requestCameraPermissionsAsync();
    if (!permission.granted) { Alert.alert('Camera permission needed', 'Allow camera access to capture a receipt.'); return; }
    const result = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.82 });
    if (result.canceled || !result.assets[0]) return;
    setBusy(true);
    try { const saved = await uploadReceipt(result.assets[0].uri, 'image/jpeg'); Alert.alert('Receipt processed', saved.extracted?.extracted_total ? `Detected total: ${money(saved.extracted.extracted_total)}. Review before creating a transaction.` : `Receipt securely uploaded. ${saved.ocrError || 'No total was detected; review the receipt in the web workspace.'}`); }
    catch (e) { Alert.alert('Upload failed', (e as Error).message); }
    finally { setBusy(false); }
  }

  async function understandVoiceExpense() {
    setBusy(true);
    try { const result = await api.parseVoiceExpense(voiceTranscript); setVoicePreview(result); }
    catch (e) { Alert.alert('Could not understand expense', (e as Error).message); }
    finally { setBusy(false); }
  }

  async function retryDraft(draft: (typeof offlineDrafts)[number]) {
    try { const { id, ...payload } = draft; await api.addTransaction(payload); const next = offlineDrafts.filter(item => item.id !== id); setOfflineDrafts(next); await AsyncStorage.setItem('smartspend_offline_drafts', JSON.stringify(next)); await load(); Alert.alert('Draft synced', 'The transaction is now saved to your account.'); }
    catch (e) { Alert.alert('Still unable to sync', (e as Error).message); }
  }

  async function logout() { await supabase?.auth.signOut(); setSignedIn(false); setTab('home'); }

  if (!sessionReady) return <SafeAreaView style={styles.center}><ActivityIndicator size="large" color="#2878FF" /><Text style={styles.muted}>Loading SmartSpend…</Text></SafeAreaView>;
  if (!signedIn) return <SafeAreaView style={styles.authPage}><StatusBar barStyle="light-content" /><View style={styles.brandMark}><Text style={styles.brandGlyph}>S</Text></View><Text style={styles.brand}>SmartSpend <Text style={styles.ai}>AI</Text></Text><Text style={styles.tagline}>Your money, in better focus.</Text><View style={styles.authCard}><Text style={styles.heading}>{registerMode ? 'Create your account' : 'Welcome back'}</Text><Text style={styles.muted}>{registerMode ? 'Start building healthier money habits.' : 'Sign in to continue to your finances.'}</Text>{registerMode && <TextInput style={styles.input} placeholder="Full name" value={fullName} onChangeText={setFullName} autoCapitalize="words" /> }<TextInput style={styles.input} placeholder="Email address" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" /><TextInput style={styles.input} placeholder="Password" value={password} onChangeText={setPassword} secureTextEntry />{!!error && <Text style={styles.error}>{error}</Text>}<Pressable style={styles.primaryButton} onPress={authenticate} disabled={busy}><Text style={styles.primaryText}>{busy ? 'Please wait…' : registerMode ? 'Create account' : 'Sign in'}</Text></Pressable><Pressable onPress={() => { setRegisterMode(v => !v); setError(''); }}><Text style={styles.switchText}>{registerMode ? 'Already have an account? Sign in' : 'New to SmartSpend? Create an account'}</Text></Pressable></View><Text style={styles.footerNote}>Secure sign-in powered by Supabase</Text></SafeAreaView>;

  const Header = ({ title, subtitle }: { title: string; subtitle?: string }) => <View style={styles.header}><View><Text style={styles.headerTitle}>{title}</Text>{!!subtitle && <Text style={styles.headerSub}>{subtitle}</Text>}</View><View style={styles.avatar}><Text style={styles.avatarText}>S</Text></View></View>;
  const TransactionRow = ({ item }: { item: Transaction }) => <View style={styles.row}><View style={[styles.rowIcon, item.transaction_type === 'income' ? styles.incomeBg : styles.expenseBg]}><Text style={styles.rowIconText}>{item.transaction_type === 'income' ? '↙' : item.transaction_type === 'transfer' ? '⇄' : '↗'}</Text></View><View style={styles.rowMain}><Text style={styles.rowTitle} numberOfLines={1}>{item.description || item.transaction_type}</Text><Text style={styles.rowSub}>{item.date} · {item.transaction_type}</Text></View><Text style={[styles.rowAmount, item.transaction_type === 'income' ? styles.income : styles.dark]}>{item.transaction_type === 'income' ? '+' : '−'}{money(item.amount, item.currency)}</Text></View>;

  return <SafeAreaView style={styles.page}><StatusBar barStyle="light-content" /><ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor="#2878FF" />}>
    {tab === 'home' && <><Header title="Overview" subtitle="Here's your financial snapshot" /><View style={styles.balanceCard}><Text style={styles.balanceLabel}>TOTAL ACCOUNT BALANCE</Text><Text style={styles.balanceValue}>{money(totalBalance, accounts[0]?.currency || 'INR')}</Text><Text style={styles.balanceHint}>{accounts.length} active account{accounts.length === 1 ? '' : 's'}</Text><View style={styles.balanceDivider} /><View style={styles.balanceStats}><View><Text style={styles.balanceStatLabel}>Income this month</Text><Text style={styles.balanceStatValue}>+{money(monthIncome)}</Text></View><View><Text style={styles.balanceStatLabel}>Expenses this month</Text><Text style={styles.balanceStatValue}>−{money(monthExpense)}</Text></View></View></View><View style={styles.sectionHead}><Text style={styles.sectionTitle}>Recent activity</Text><Pressable onPress={() => setTab('activity')}><Text style={styles.link}>See all</Text></Pressable></View>{transactions.slice(0, 5).map(item => <TransactionRow key={item.id} item={item} />)}{transactions.length === 0 && <Text style={styles.empty}>Your transactions will appear here.</Text>}<View style={styles.sectionHead}><Text style={styles.sectionTitle}>Savings goals</Text></View>{goals.slice(0, 3).map(goal => <View key={goal.id} style={styles.progressCard}><View style={styles.between}><Text style={styles.rowTitle}>{goal.title}</Text><Text style={styles.progressPercent}>{Math.round(goal.progress_percentage || 0)}%</Text></View><View style={styles.track}><View style={[styles.fill, { width: `${Math.min(100, Math.max(0, goal.progress_percentage || 0))}%` }]} /></View><Text style={styles.rowSub}>{money(goal.current_amount)} of {money(goal.target_amount)}</Text></View>)}</>}
    {tab === 'home' && <View style={styles.progressCard}><Text style={styles.sectionTitle}>Financial intelligence</Text>{forecast?.available ? forecast.forecast?.slice(0, 3).map(item => <View key={item.month} style={styles.between}><Text style={styles.rowSub}>{item.month} estimate</Text><Text style={styles.rowTitle}>{money(item.estimated_expense_minor / 100)}</Text></View>) : <Text style={styles.rowSub}>{forecast?.reason || 'Forecast will appear when enough expense history is available.'}</Text>}<Text style={styles.rowSub}>{anomalyCount === null ? 'Unusual activity review unavailable' : `${anomalyCount} unusual expense${anomalyCount === 1 ? '' : 's'} to review`}</Text></View>}
    {tab === 'activity' && <><Header title="Transactions" subtitle={`${transactions.length} recent records`} />{offlineDrafts.length > 0 && <View style={styles.moreCard}><Text style={styles.sectionTitle}>Offline drafts ({offlineDrafts.length})</Text><Text style={styles.rowSub}>Stored on this device. Check your web transaction list before syncing to avoid duplicates.</Text>{offlineDrafts.map(d => <View key={d.id} style={styles.noticeRow}><Text style={styles.rowTitle}>{d.description} · {money(d.amount, d.currency)}</Text><Pressable onPress={() => retryDraft(d)}><Text style={styles.link}>Retry sync</Text></Pressable></View>)}</View>}{transactions.map(item => <TransactionRow key={item.id} item={item} />)}{transactions.length === 0 && <Text style={styles.empty}>No transactions yet. Add your first one.</Text>}</>}
    {tab === 'add' && <><Header title="Add transaction" subtitle="Record money in or money out" /><View style={styles.formCard}><View style={styles.segment}><Pressable onPress={() => { setKind('expense'); setCategoryId(''); setAiSuggestion(null); }} style={[styles.segmentButton, kind === 'expense' && styles.segmentActive]}><Text style={[styles.segmentText, kind === 'expense' && styles.segmentTextActive]}>Expense</Text></Pressable><Pressable onPress={() => { setKind('income'); setCategoryId(''); setAiSuggestion(null); }} style={[styles.segmentButton, kind === 'income' && styles.segmentActive]}><Text style={[styles.segmentText, kind === 'income' && styles.segmentTextActive]}>Income</Text></Pressable></View><Text style={styles.fieldLabel}>Amount</Text><TextInput style={styles.amountInput} placeholder="0.00" value={amount} onChangeText={setAmount} keyboardType="decimal-pad" /><Text style={styles.fieldLabel}>Description</Text><TextInput style={styles.input} placeholder="e.g. Groceries" value={description} onChangeText={setDescription} /><Pressable style={styles.secondaryButton} onPress={suggestCategory} disabled={busy}><Text style={styles.secondaryText}>{busy ? 'Please wait…' : '✦ Suggest category with AI'}</Text></Pressable>{aiSuggestion && <Text style={styles.aiHint}>AI suggests {aiSuggestion.category_name} · {(aiSuggestion.confidence * 100).toFixed(0)}% confidence. You can change the category below.</Text>}<Text style={styles.fieldLabel}>Account</Text><View style={styles.choiceWrap}>{accounts.map(a => <Pressable key={a.id} style={[styles.choice, accountId === a.id && styles.choiceActive]} onPress={() => setAccountId(a.id)}><Text style={[styles.choiceText, accountId === a.id && styles.choiceTextActive]}>{a.name}</Text></Pressable>)}</View><Text style={styles.fieldLabel}>Category (optional)</Text><View style={styles.choiceWrap}>{categories.filter(c => c.type === kind || c.type === 'both').slice(0, 18).map(c => <Pressable key={c.id} style={[styles.choice, categoryId === c.id && styles.choiceActive]} onPress={() => setCategoryId(categoryId === c.id ? '' : c.id)}><Text style={[styles.choiceText, categoryId === c.id && styles.choiceTextActive]}>{c.name}</Text></Pressable>)}</View><Pressable style={styles.primaryButton} onPress={saveTransaction} disabled={busy}><Text style={styles.primaryText}>{busy ? 'Saving…' : 'Save transaction'}</Text></Pressable></View></>}
    {tab === 'insights' && <><Header title="Insights" subtitle="Understand where your money goes" />
      <View style={styles.balanceCard}><Text style={styles.balanceLabel}>MONTHLY CASH FLOW</Text><Text style={styles.balanceValue}>{money(monthIncome - monthExpense)}</Text><Text style={styles.balanceHint}>Income minus expenses this month</Text><View style={styles.balanceDivider} /><View style={styles.balanceStats}><View><Text style={styles.balanceStatLabel}>Income</Text><Text style={styles.balanceStatValue}>{money(monthIncome)}</Text></View><View><Text style={styles.balanceStatLabel}>Expenses</Text><Text style={styles.balanceStatValue}>{money(monthExpense)}</Text></View></View></View>
      <View style={styles.moreCard}><Text style={styles.sectionTitle}>Spending by category</Text>{categories.filter(c => c.type === 'expense' || c.type === 'both').map(category => { const total = transactions.filter(t => t.category_id === category.id && t.transaction_type === 'expense').reduce((sum,t) => sum + Number(t.amount || 0),0); return total > 0 ? <View key={category.id} style={{marginTop:14}}><View style={styles.between}><Text style={styles.rowTitle}>{category.name}</Text><Text style={styles.rowAmount}>{money(total)}</Text></View><View style={styles.track}><View style={[styles.fill,{width:`${Math.min(100,monthExpense ? total/monthExpense*100 : 0)}%`}]} /></View></View> : null; })}{transactions.length === 0 && <Text style={styles.rowSub}>Add transactions to unlock spending breakdowns.</Text>}</View>
      <View style={styles.moreCard}><Text style={styles.sectionTitle}>Expense forecast</Text>{forecast?.available ? forecast.forecast?.map(item => <View key={item.month} style={styles.between}><Text style={styles.rowSub}>{item.month}</Text><Text style={styles.rowTitle}>{money(item.estimated_expense_minor / 100)}</Text></View>) : <Text style={styles.rowSub}>{forecast?.reason || 'Forecast will appear when enough expense history is available.'}</Text>}<Text style={styles.rowSub}>{anomalyCount === null ? 'Unusual activity review unavailable' : `${anomalyCount} unusual expense${anomalyCount === 1 ? '' : 's'} to review`}</Text></View>
      <View style={styles.moreCard}><Text style={styles.sectionTitle}>Accounts</Text>{accounts.map(a => <View key={a.id} style={styles.between}><View><Text style={styles.rowTitle}>{a.name}</Text><Text style={styles.rowSub}>{a.account_type.replace('_',' ')}</Text></View><Text style={styles.rowAmount}>{money(a.balance,a.currency)}</Text></View>)}</View>
    </>}
    {tab === 'budgets' && <><Header title="Budgets" subtitle="Keep spending on track" />{budgets.map(b => <View key={b.id} style={styles.progressCard}><View style={styles.between}><Text style={styles.rowTitle}>{b.name || 'Monthly budget'}</Text><Text style={styles.progressPercent}>{Math.round(b.percentage || 0)}%</Text></View><Text style={styles.rowSub}>{money(b.spent, b.currency)} spent of {money(b.amount, b.currency)}</Text><View style={styles.track}><View style={[styles.fill, (b.percentage || 0) >= 100 && styles.fillDanger, { width: `${Math.min(100, Math.max(0, b.percentage || 0))}%` }]} /></View><Text style={styles.rowSub}>{money(b.remaining, b.currency)} remaining · {b.period}</Text></View>)}{budgets.length === 0 && <Text style={styles.empty}>No budgets yet. Create budgets in the SmartSpend web dashboard.</Text>}<View style={styles.sectionHead}><Text style={styles.sectionTitle}>Accounts</Text></View>{accounts.map(a => <View key={a.id} style={styles.row}><View style={styles.rowIcon}><Text style={styles.rowIconText}>▣</Text></View><View style={styles.rowMain}><Text style={styles.rowTitle}>{a.name}</Text><Text style={styles.rowSub}>{a.account_type.replace('_', ' ')}</Text></View><Text style={styles.rowAmount}>{money(a.balance, a.currency)}</Text></View>)}</>}
    {tab === 'more' && <><Header title="More" subtitle="Your financial tools" /><View style={styles.moreCard}><Text style={styles.sectionTitle}>Savings goals</Text>{goals.map(g => <View key={g.id} style={styles.progressCard}><Text style={styles.rowTitle}>{g.title}</Text><Text style={styles.rowSub}>{money(g.current_amount)} / {money(g.target_amount)}</Text><View style={styles.track}><View style={[styles.fill, { width: `${Math.min(100, Math.max(0, g.progress_percentage || 0))}%` }]} /></View></View>)}{goals.length === 0 && <Text style={styles.rowSub}>No savings goals yet.</Text>}</View><View style={styles.moreCard}><Text style={styles.sectionTitle}>Voice expense entry</Text><Text style={styles.rowSub}>Use your keyboard microphone to dictate, or type: “I spent 250 rupees on lunch today”.</Text><TextInput style={styles.input} placeholder="Dictate or type your expense..." value={voiceTranscript} onChangeText={setVoiceTranscript} /><Pressable style={styles.primaryButton} onPress={understandVoiceExpense} disabled={busy || voiceTranscript.trim().length < 3}><Text style={styles.primaryText}>Understand expense</Text></Pressable>{voicePreview && <View style={styles.assistantBubble}><Text style={styles.dark}>Review: {money(voicePreview.amount)} · {voicePreview.transaction_type}</Text><Text style={styles.rowSub}>{voicePreview.date} · {voicePreview.category_name || 'Choose category manually'}</Text><Text style={styles.rowSub}>{voicePreview.description}</Text><Text style={styles.rowSub}>Preview only. Confirm by entering the details in Add Transaction.</Text></View>}</View><View style={styles.moreCard}><Text style={styles.sectionTitle}>Personal financial assistant</Text>{assistantMessages.slice(-8).map((message, index) => <View key={`${index}-${message.role}`} style={styles.assistantBubble}><Text style={styles.rowSub}>{message.role === 'user' ? 'You' : 'SmartSpend AI'}</Text><Text style={styles.dark}>{message.text}</Text></View>)}<TextInput style={styles.input} placeholder="Ask about Spending, income or trends..." value={assistantQuestion} onChangeText={setAssistantQuestion} /><Pressable style={styles.primaryButton} onPress={askFinancialAssistant} disabled={assistantBusy || assistantQuestion.trim().length < 2}><Text style={styles.primaryText}>{assistantBusy ? 'Analysing...' : 'Ask SmartSpend AI'}</Text></Pressable><Text style={styles.rowSub}>Based on your recorded transactions; planning insights only.</Text></View><View style={styles.moreCard}><Text style={styles.sectionTitle}>Receipts</Text><Text style={styles.rowSub}>Capture and securely save a receipt image to your private receipts storage.</Text><Pressable style={styles.primaryButton} onPress={captureReceipt} disabled={busy}><Text style={styles.primaryText}>{busy ? 'Uploading…' : 'Capture receipt'}</Text></Pressable></View><View style={styles.moreCard}><Text style={styles.sectionTitle}>Notifications</Text>{notifications.slice(0, 10).map(n => <View key={n.id} style={styles.noticeRow}><Text style={styles.rowTitle}>{n.title || 'SmartSpend update'}</Text><Text style={styles.rowSub}>{n.message || n.body || 'Financial notification'}</Text></View>)}{notifications.length === 0 && <Text style={styles.rowSub}>You're all caught up.</Text>}</View><Pressable style={styles.logoutButton} onPress={logout}><Text style={styles.logoutText}>Sign out</Text></Pressable></>}
  </ScrollView><View style={styles.tabBar}>{([['home', 'Home', '⌂'], ['activity', 'Activity', '↕'], ['add', 'Add', '+'], ['insights', 'Insights', '◉'], ['budgets', 'Budgets', '◫'], ['more', 'More', '•••']] as [Tab, string, string][]).map(([key, label, glyph]) => <Pressable key={key} style={styles.tabItem} onPress={() => setTab(key)}><View style={[styles.tabGlyphWrap, tab === key && styles.tabGlyphActive]}><Text style={[styles.tabGlyph, tab === key && styles.tabGlyphSelected]}>{glyph}</Text></View><Text style={[styles.tabLabel, tab === key && styles.tabLabelSelected]}>{label}</Text></Pressable>)}</View></SafeAreaView>;
}

const styles = StyleSheet.create({
  assistantBubble: { backgroundColor: '#0D1727', borderRadius: 12, padding: 10, marginTop: 8 },
  secondaryButton: { borderWidth: 1, borderColor: '#2878FF', borderRadius: 12, padding: 12, alignItems: 'center', marginTop: 10 }, secondaryText: { color: '#2878FF', fontWeight: '700' }, aiHint: { color: '#65CFFF', fontSize: 12, marginTop: 8 },
  page: { flex: 1, backgroundColor: '#090D16' }, content: { paddingHorizontal: 20, paddingTop: 14, paddingBottom: 30 }, center: { flex: 1, justifyContent: 'center', alignItems: 'center', gap: 12, backgroundColor: '#090D16' }, authPage: { flex: 1, backgroundColor: '#090D16', padding: 24, justifyContent: 'center' }, brandMark: { width: 58, height: 58, borderRadius: 19, backgroundColor: '#2878FF', alignItems: 'center', justifyContent: 'center', alignSelf: 'center', marginBottom: 14 }, brandGlyph: { color: '#111827', fontSize: 32, fontWeight: '900' }, brand: { fontSize: 29, fontWeight: '800', color: '#EEF4FF', textAlign: 'center' }, ai: { color: '#2878FF' }, tagline: { color: '#91A0B8', textAlign: 'center', marginTop: 5, marginBottom: 28 }, authCard: { backgroundColor: '#111827', borderWidth: 1, borderColor: '#26364D', padding: 22, borderRadius: 22, shadowColor: '#18213B', shadowOpacity: 0.06, shadowRadius: 20, elevation: 3 }, heading: { fontSize: 23, fontWeight: '800', color: '#EEF4FF' }, muted: { color: '#91A0B8', marginTop: 6, marginBottom: 18 }, input: { backgroundColor: '#0D1727', borderColor: '#26364D', borderWidth: 1, borderRadius: 12, paddingHorizontal: 14, paddingVertical: 14, color: '#EEF4FF', marginTop: 10 }, primaryButton: { backgroundColor: '#2878FF', borderRadius: 13, shadowColor: '#2878FF', shadowOpacity: 0.22, shadowRadius: 12, elevation: 5, alignItems: 'center', paddingVertical: 16, marginTop: 18 }, primaryText: { color: '#111827', fontWeight: '800', fontSize: 15 }, switchText: { color: '#2878FF', fontWeight: '700', textAlign: 'center', marginTop: 18 }, footerNote: { color: '#71829E', fontSize: 12, textAlign: 'center', marginTop: 24 }, error: { color: '#FF8494', marginTop: 10 }, header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 22 }, headerTitle: { color: '#EEF4FF', fontSize: 27, fontWeight: '800', letterSpacing: -0.7 }, headerSub: { color: '#91A0B8', marginTop: 4, fontSize: 13 }, avatar: { width: 42, height: 42, borderRadius: 14, backgroundColor: '#19385E', alignItems: 'center', justifyContent: 'center' }, avatarText: { color: '#2878FF', fontWeight: '900', fontSize: 18 }, balanceCard: { backgroundColor: '#101F37', borderRadius: 23, padding: 22, borderWidth: 1, borderColor: '#2B5C91', shadowColor: '#2878FF', shadowOpacity: 0.22, shadowRadius: 20, elevation: 7, marginBottom: 27 }, balanceLabel: { color: '#9BB4D6', fontSize: 10, fontWeight: '800', letterSpacing: 1.2 }, balanceValue: { color: '#111827', fontSize: 33, fontWeight: '800', marginTop: 9 }, balanceHint: { color: '#B5C9E5', marginTop: 4, fontSize: 12 }, balanceDivider: { height: 1, backgroundColor: '#29415F', marginVertical: 18 }, balanceStats: { flexDirection: 'row', justifyContent: 'space-between' }, balanceStatLabel: { color: '#9BB4D6', fontSize: 11 }, balanceStatValue: { color: '#111827', fontSize: 14, fontWeight: '700', marginTop: 5 }, sectionHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, marginTop: 6 }, sectionTitle: { color: '#EEF4FF', fontSize: 17, fontWeight: '800' }, link: { color: '#2878FF', fontWeight: '700', fontSize: 13 }, row: { backgroundColor: '#111827', padding: 13, borderRadius: 15, borderWidth: 1, borderColor: '#26364D', flexDirection: 'row', alignItems: 'center', marginBottom: 9 }, rowIcon: { width: 39, height: 39, borderRadius: 13, backgroundColor: '#17365D', alignItems: 'center', justifyContent: 'center' }, incomeBg: { backgroundColor: '#10372F' }, expenseBg: { backgroundColor: '#1118270F0' }, rowIconText: { fontSize: 19, color: '#2878FF', fontWeight: '700' }, rowMain: { flex: 1, marginLeft: 11 }, rowTitle: { color: '#EAF2FF', fontWeight: '700', fontSize: 13 }, rowSub: { color: '#91A0B8', fontSize: 11, marginTop: 4 }, rowAmount: { color: '#EAF2FF', fontSize: 12, fontWeight: '800' }, income: { color: '#169B69' }, dark: { color: '#EAF2FF' }, empty: { color: '#91A0B8', textAlign: 'center', padding: 28, backgroundColor: '#111827', borderRadius: 16, marginBottom: 12 }, progressCard: { backgroundColor: '#111827', borderWidth: 1, borderColor: '#26364D', padding: 16, borderRadius: 16, borderWidth: 1, borderColor: '#26364D', marginBottom: 10 }, between: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }, progressPercent: { color: '#2878FF', fontWeight: '800', fontSize: 12 }, track: { height: 7, backgroundColor: '#26364D', borderRadius: 8, overflow: 'hidden', marginTop: 12, marginBottom: 7 }, fill: { height: '100%', backgroundColor: '#2878FF', borderRadius: 8 }, fillDanger: { backgroundColor: '#D94C61' }, formCard: { backgroundColor: '#111827', borderWidth: 1, borderColor: '#26364D', padding: 17, borderRadius: 19, borderWidth: 1, borderColor: '#26364D' }, segment: { flexDirection: 'row', backgroundColor: '#F1F2F7', padding: 4, borderRadius: 12, marginBottom: 18 }, segmentButton: { flex: 1, alignItems: 'center', padding: 11, borderRadius: 9 }, segmentActive: { backgroundColor: '#2878FF' }, segmentText: { color: '#A8B8D0', fontWeight: '700' }, segmentTextActive: { color: '#111827' }, fieldLabel: { color: '#5D667A', fontWeight: '700', fontSize: 12, marginTop: 12 }, amountInput: { color: '#EEF4FF', fontSize: 30, fontWeight: '800', borderBottomWidth: 1, borderBottomColor: '#26364D', paddingVertical: 12 }, choiceWrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 10 }, choice: { paddingVertical: 9, paddingHorizontal: 12, borderRadius: 20, borderWidth: 1, borderColor: '#2A3B53', backgroundColor: '#111827' }, choiceActive: { borderColor: '#2878FF', backgroundColor: '#183B65' }, choiceText: { color: '#A8B8D0', fontSize: 12, fontWeight: '600' }, choiceTextActive: { color: '#2878FF' }, moreCard: { backgroundColor: '#111827', borderWidth: 1, borderColor: '#26364D', padding: 16, borderRadius: 17, borderWidth: 1, borderColor: '#26364D', marginBottom: 13 }, noticeRow: { borderTopWidth: 1, borderTopColor: '#26364D', paddingVertical: 12 }, logoutButton: { padding: 16, borderRadius: 13, borderWidth: 1, borderColor: '#623443', alignItems: 'center', marginTop: 5 }, logoutText: { color: '#FF8494', fontWeight: '800' }, tabBar: { backgroundColor: '#0D1727', borderTopWidth: 1, borderTopColor: '#EEF0F4', paddingTop: 8, paddingBottom: Platform.OS === 'ios' ? 2 : 8, flexDirection: 'row', justifyContent: 'space-around' }, tabItem: { alignItems: 'center', flex: 1, gap: 3 }, tabGlyphWrap: { width: 38, height: 29, borderRadius: 10, alignItems: 'center', justifyContent: 'center' }, tabGlyphActive: { backgroundColor: '#17365D' }, tabGlyph: { color: '#9AA2B2', fontSize: 21, fontWeight: '700' }, tabGlyphSelected: { color: '#2878FF' }, tabLabel: { color: '#9AA2B2', fontSize: 10, fontWeight: '600' }, tabLabelSelected: { color: '#2878FF' },
});
