import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type Account,
  type Budget,
  type Category,
  type Goal,
  type Notification,
  type Receipt,
  type RecurringPayment,
  uploadReceiptFile,
  deleteReceiptFile,
} from "../../api/client";
import { formatMoney as money } from "../../shared/formatters";
import { EmptyState as Empty } from "../../shared/EmptyState";

type FinancialItem = Budget | Goal | RecurringPayment | Receipt | Notification;

function VoiceExpenseEntry() {
  const [transcript, setTranscript] = useState("");
  const [parsed, setParsed] = useState<Awaited<ReturnType<typeof api.parseVoiceExpense>> | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const startSpeech = () => {
    type SpeechRecognitionResultEvent = {
      results?: ArrayLike<ArrayLike<{ transcript?: string }>>;
    };
    type SpeechRecognitionLike = {
      lang: string;
      interimResults: boolean;
      maxAlternatives: number;
      onresult: ((event: SpeechRecognitionResultEvent) => void) | null;
      onerror: (() => void) | null;
      start: () => void;
    };
    type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;
    const speechWindow = window as typeof window & {
      SpeechRecognition?: SpeechRecognitionConstructor;
      webkitSpeechRecognition?: SpeechRecognitionConstructor;
    };
    const SpeechRecognition = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!SpeechRecognition) { setMessage("Speech recognition is not supported in this browser. Type your expense sentence below."); return; }
    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => setTranscript(event.results?.[0]?.[0]?.transcript || "");
    recognition.onerror = () => setMessage("Microphone recognition failed. Check browser microphone permission or type the sentence.");
    recognition.start();
  };
  const parse = async () => {
    setBusy(true); setMessage(""); setParsed(null);
    try { setParsed(await api.parseVoiceExpense(transcript)); }
    catch (e) { setMessage(e instanceof Error ? e.message : "Could not understand the expense."); }
    finally { setBusy(false); }
  };
  return <section className="panel full-panel" style={{ marginBottom: 16 }}>
    <div className="panel-heading"><div><h3>🎙️ Add an expense by voice</h3><p>Speak naturally, then review the structured result before saving it.</p></div></div>
    <div className="financial-form">
      <label>Say or type an expense<input value={transcript} onChange={e => setTranscript(e.target.value)} placeholder="I spent 250 rupees on lunch today" /></label>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <button type="button" className="secondary-btn" onClick={startSpeech}>🎤 Start speaking</button>
        <button type="button" className="primary-btn" disabled={busy || transcript.trim().length < 3} onClick={() => void parse()}>{busy ? "Understanding…" : "Understand expense"}</button>
      </div>
      {message && <small role="status">{message}</small>}
      {parsed && <div className="form-success" role="status">
        <b>Review before adding a transaction</b><br />
        Amount: {money(parsed.amount)} · Type: {parsed.transaction_type}<br />
        Date: {parsed.date} · Category: {parsed.category_name || "Choose a category manually"}<br />
        Description: {parsed.description}<br />
        This is a preview only. Use Add Transaction to confirm and save it.
      </div>}
    </div>
  </section>;
}

export function FinancialWorkspace({ module, categories, accounts }: { module: "budgets" | "goals" | "recurring" | "receipts" | "notifications"; categories: Category[]; accounts: Account[] }) {
  const [items, setItems] = useState<FinancialItem[]>([]);
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [receiptAccountId, setReceiptAccountId] = useState("");
  const [receiptBusyId, setReceiptBusyId] = useState("");
  const load = async () => {
    setBusy(true); setError("");
    try {
      const result = module === "budgets" ? await api.budgets()
        : module === "goals" ? await api.goals()
        : module === "recurring" ? await api.recurringPayments()
        : module === "receipts" ? await api.receipts()
        : await api.notifications();
      if (module === "budgets" && "budgets" in result) setItems(result.budgets);
      else if (module === "goals" && "goals" in result) setItems(result.goals);
      else if (module === "recurring" && "recurring_payments" in result) setItems(result.recurring_payments);
      else if (module === "receipts" && "receipts" in result) setItems(result.receipts);
      else if (module === "notifications" && "notifications" in result) setItems(result.notifications);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load this module"); }
    finally { setBusy(false); }
  };
  useEffect(() => { void load(); }, [module]);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setSaving(true); setError(""); setNotice("");
    const f = new FormData(e.currentTarget);
    const value = (k: string) => String(f.get(k) || "");
    try {
      if (module === "budgets") await api.createBudget({ name: value("name"), category_id: value("category_id") || null, amount: Number(value("amount")), currency: "INR", period: value("period"), start_date: value("start_date"), warning_thresholds: value("warning_thresholds").split(",").map((x) => Number(x.trim())).filter((x) => Number.isFinite(x) && x > 0 && x < 100) });
      if (module === "goals") await api.createGoal({ title: value("title"), target_amount: Number(value("target_amount")), current_amount: 0, currency: "INR", target_date: value("target_date") || null });
      if (module === "recurring") await api.createRecurringPayment({ merchant: value("merchant"), amount: Number(value("amount")), currency: "INR", frequency: value("frequency"), start_date: value("start_date"), next_expected_date: value("next_expected_date"), status: "active", ...(value("frequency") === "monthly" ? { day_of_month: Number(value("day_of_month")) } : {}), ...(value("frequency") === "weekly" ? { day_of_week: Number(value("day_of_week")) } : {}) });
      if (module === "receipts") {
        const file = (e.currentTarget.elements.namedItem("receipt_file") as HTMLInputElement | null)?.files?.[0];
        if (!file) throw new Error("Choose a receipt file first.");
        if (file.size > 10 * 1024 * 1024) throw new Error("Receipt must be 10 MB or smaller.");
        if (!["image/jpeg", "image/png", "image/webp", "application/pdf"].includes(file.type)) throw new Error("Use a JPG, PNG, WEBP or PDF receipt.");
        const uploaded = await uploadReceiptFile(file);
        const created = await api.createReceipt({ file_path: uploaded.path, file_size: file.size, mime_type: file.type });
        try {
          const scanned = await api.scanReceipt(created.id);
          setNotice(scanned.message + (scanned.receipt.extracted_total ? ` Detected total: ${money(Number(scanned.receipt.extracted_total))}.` : " Please review the extracted text."));
        } catch (scanError) {
          setNotice("Receipt uploaded securely. OCR could not complete: " + (scanError instanceof Error ? scanError.message : "unknown error") + " You can retry after configuring the OCR engine.");
        }
      }
      if (module === "notifications") throw new Error("Notifications are generated by system events; manual creation is not exposed in the user interface.");
      setNotice("Saved successfully."); await load();
    } catch (err) { setError(err instanceof Error ? err.message : "Save failed"); }
    finally { setSaving(false); }
  }
  const title = ({ budgets: "Budgets", goals: "Savings goals", recurring: "Recurring payments", receipts: "Receipts", notifications: "Notifications" } as const)[module];
  return <div className="financial-workspace">
    <section className="panel full-panel">
      <div className="panel-heading"><div><h3>{title}</h3><p>{module === "budgets" ? "Track spending against your limits." : module === "goals" ? "Build progress toward the things that matter." : module === "recurring" ? "Keep upcoming subscriptions and bills organised." : module === "receipts" ? "Your receipt records and extraction status." : "Updates about your financial activity."}</p></div><button className="icon-btn" onClick={() => void load()} title="Refresh">↻</button></div>
      {error && <div className="form-error" role="alert">{error}</div>}{notice && <div className="form-success">{notice}</div>}
      {module === "budgets" && <form className="financial-form" onSubmit={submit}><label>Budget name<input name="name" placeholder="Monthly essentials" required /></label><label>Category (optional)<select name="category_id" defaultValue=""><option value="">Overall budget</option>{categories.filter((c) => c.type === "expense" && c.is_active).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label><label>Limit (₹)<input name="amount" type="number" min="0.01" step="0.01" required /></label><label>Period<select name="period"><option value="monthly">Monthly</option><option value="weekly">Weekly</option><option value="daily">Daily</option><option value="quarterly">Quarterly</option><option value="yearly">Yearly</option></select></label><label>Start date<input name="start_date" type="date" defaultValue={new Date().toISOString().slice(0,10)} required /></label><label>Warning thresholds (%)<input name="warning_thresholds" defaultValue="50,75,90" pattern="\\s*\\d{1,2}(\\s*,\\s*\\d{1,2})*\\s*" title="Enter comma-separated percentages between 1 and 99" /></label><button className="primary-btn" disabled={saving}>{saving ? "Saving…" : "Create budget"}</button></form>}
      {module === "goals" && <form className="financial-form" onSubmit={submit}><label>Goal name<input name="title" placeholder="Emergency fund" required /></label><label>Target amount (₹)<input name="target_amount" type="number" min="0.01" step="0.01" required /></label><label>Target date<input name="target_date" type="date" /></label><button className="primary-btn" disabled={saving}>{saving ? "Saving…" : "Create goal"}</button></form>}
      {module === "receipts" && <VoiceExpenseEntry />}
      {module === "receipts" && <form className="financial-form" onSubmit={submit}><label>Receipt file (JPG, PNG, WEBP or PDF)<input name="receipt_file" type="file" accept="image/jpeg,image/png,image/webp,application/pdf" required /></label><small>Maximum file size: 10 MB. Files are stored in your user-scoped Supabase Storage folder.</small><button className="primary-btn" disabled={saving}>{saving ? "Uploading…" : "Upload receipt"}</button></form>}
      {module === "recurring" && <form className="financial-form" onSubmit={submit}><label>Merchant / payment<input name="merchant" placeholder="Netflix, rent, internet…" required /></label><label>Amount (₹)<input name="amount" type="number" min="0.01" step="0.01" required /></label><label>Frequency<select name="frequency"><option value="monthly">Monthly</option><option value="weekly">Weekly</option><option value="daily">Daily</option><option value="quarterly">Quarterly</option><option value="yearly">Yearly</option></select></label><label>Day of month (monthly)<input name="day_of_month" type="number" min="1" max="31" defaultValue="1" /></label><label>Day of week (weekly: 0=Mon)<input name="day_of_week" type="number" min="0" max="6" defaultValue="0" /></label><label>Start date<input name="start_date" type="date" defaultValue={new Date().toISOString().slice(0,10)} required /></label><label>Next expected date<input name="next_expected_date" type="date" defaultValue={new Date().toISOString().slice(0,10)} required /></label><button className="primary-btn" disabled={saving}>{saving ? "Saving…" : "Add recurring payment"}</button></form>}
      {busy ? <div className="empty-state">Loading {title.toLowerCase()}…</div> : items.length === 0 ? <Empty title={`No ${title.toLowerCase()} yet`} detail="Create your first record using the form above, or check back after activity is recorded." /> : <div className="financial-list">
        {module === "budgets" && (items as Budget[]).map((item) => <article className="financial-row" key={item.id}><div className="financial-row-main"><b>{item.name ?? "Budget"}</b><small>{item.category_id ? (categories.find((c) => c.id === item.category_id)?.name || "Category budget") : "Overall budget"} · {item.period} · {Number(item.percentage || 0).toFixed(0)}% used</small><div className="category-bar-track"><span className={item.is_over_budget ? "over-budget-fill" : "budget-fill"} style={{ width: `${Math.min(100, Math.max(0, Number(item.percentage || 0)))}%` }} /></div><small>{money(item.spent)} spent · {money(item.remaining)} remaining</small></div><strong>{money(item.amount)}</strong><button className="secondary-btn" onClick={async () => { if (confirm("Delete this budget?")) { await api.deleteBudget(item.id); await load(); } }}>Delete</button></article>)}
        {module === "goals" && (items as Goal[]).map((item) => <article className="financial-row" key={item.id}><div className="financial-row-main"><b>{item.title}</b><small>{Number(item.progress_percentage || 0).toFixed(0)}% complete · {money(item.remaining)} remaining{item.required_monthly_contribution != null ? ` · ${money(item.required_monthly_contribution)}/month target` : ""}</small></div><strong>{money(item.target_amount)}</strong><button className="secondary-btn" onClick={async () => { const amt = Number(prompt("Contribution amount (₹):")); if (amt > 0) { await api.contributeGoal(item.id, amt); await load(); } }}>Add contribution</button><button className="secondary-btn" onClick={async () => { if (confirm("Delete this savings goal?")) { await api.deleteGoal(item.id); await load(); } }}>Delete</button></article>)}
        {module === "recurring" && (items as RecurringPayment[]).map((item) => <article className="financial-row" key={item.id}><div className="financial-row-main"><b>{item.merchant}</b><small>{item.frequency} · next {item.next_expected_date} · {item.status}</small></div><strong>{money(item.amount)}</strong><button className="secondary-btn" onClick={async () => { await api.updateRecurringPayment(item.id, { status: item.status === "active" ? "paused" : "active" }); await load(); }}>{item.status === "active" ? "Pause" : "Resume"}</button><button className="secondary-btn" onClick={async () => { if (confirm("Delete this recurring payment?")) { await api.deleteRecurringPayment(item.id); await load(); } }}>Delete</button></article>)}
        {module === "receipts" && (items as Receipt[]).map((item) => <article className="financial-row" key={item.id}><div className="financial-row-main"><b>{item.extracted_merchant ?? "Receipt"}</b><small>{item.status || "uploaded"} · {item.mime_type || "file"}{item.extracted_date ? ` · ${item.extracted_date}` : ""}</small></div><strong>{item.extracted_total != null ? money(item.extracted_total) : ""}</strong>{item.status === "failed" && <button className="secondary-btn" onClick={async () => { setReceiptBusyId(item.id); try { const result = await api.scanReceipt(item.id); setNotice(result.message); await load(); } catch (err) { setError(err instanceof Error ? err.message : "OCR retry failed"); } finally { setReceiptBusyId(""); } }}>{receiptBusyId === item.id ? "Scanning…" : "Retry OCR"}</button>}{item.extracted_total != null && item.status !== "confirmed" && <><select aria-label="Account for receipt transaction" value={receiptAccountId} onChange={e => setReceiptAccountId(e.target.value)}><option value="">Select account</option>{accounts.filter(a => !a.is_archived).map(a => <option key={a.id} value={a.id}>{a.name}</option>)}</select><button className="secondary-btn" disabled={!receiptAccountId || receiptBusyId === item.id} onClick={async () => { const account = accounts.find(a => a.id === receiptAccountId); if (!account) return; const amountText = prompt("Review or correct the receipt total:", String(item.extracted_total)); if (amountText === null) return; const amount = Number(amountText); if (!Number.isFinite(amount) || amount <= 0) { setError("Enter a valid receipt amount greater than zero."); return; } const merchant = prompt("Review or correct the merchant:", item.extracted_merchant || "") ?? ""; const txDate = prompt("Review or correct the transaction date (YYYY-MM-DD):", item.extracted_date || new Date().toISOString().slice(0,10)); if (!txDate) return; setReceiptBusyId(item.id); try { const description = `Receipt - ${merchant || "purchase"}`; const dupe = await api.checkExpenseDuplicate({ amount, date: txDate, description, merchant }); if (dupe.possible_duplicate && !confirm("A similar expense already exists. Create another transaction anyway?")) return; await api.createTransaction({ amount, transaction_type: "expense", date: txDate, description, merchant: merchant || null, account_id: account.id, currency: account.currency }); await api.updateReceipt(item.id, { status: "confirmed" }); setNotice("Receipt expense created successfully."); await load(); } catch (err) { setError(err instanceof Error ? err.message : "Could not create transaction"); } finally { setReceiptBusyId(""); } }}>{receiptBusyId === item.id ? "Saving…" : "Create expense"}</button></>}<button className="secondary-btn" onClick={async () => { if (confirm("Delete this receipt and its stored file?")) { await deleteReceiptFile(item.file_path); await api.deleteReceipt(item.id); await load(); } }}>Delete</button></article>)}
        {module === "notifications" && (items as Notification[]).map((item) => <article className="financial-row" key={item.id}><div className="financial-row-main"><b>{item.title}</b><small>{item.message} · {item.read_at ? "Read" : "Unread"}</small></div><strong />{!item.read_at && <button className="secondary-btn" onClick={async () => { await api.markNotificationRead(item.id); await load(); }}>Mark read</button>}{item.read_at && <span className="status-pill">Read</span>}</article>)}
      </div>}
      <br></br>
      {module === "notifications" && (items as Notification[]).some((x) => !x.read_at) && <button className="secondary-btn" onClick={async () => { await api.markAllNotificationsRead(); await load(); }}>Mark all as read</button>}
    </section>
  </div>;
}
