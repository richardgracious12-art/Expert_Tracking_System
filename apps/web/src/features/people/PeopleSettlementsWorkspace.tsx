import { useEffect, useMemo, useState, type FormEvent } from "react";
import { ArrowDownLeft, ArrowUpRight, HandCoins, Plus, RefreshCw, Users } from "lucide-react";
import { api, type PeopleMoneyItem } from "../../api/client";
import { formatMoney } from "../../shared/formatters";

const today = () => new Date().toISOString().slice(0, 10);
type Filter = "all" | "lent" | "borrowed" | "entrusted" | "transfer";
const label = (kind: PeopleMoneyItem["kind"]) => ({
  lent: "Money lent", borrowed: "Money borrowed", entrusted: "Money entrusted", transfer: "Money transferred",
}[kind]);

export function PeopleSettlementsWorkspace() {
  const [items, setItems] = useState<PeopleMoneyItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [paying, setPaying] = useState<PeopleMoneyItem | null>(null);
  const [filter, setFilter] = useState<Filter>("all");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    setLoading(true); setError("");
    try { setItems((await api.peopleMoneyItems()).items); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not load settlements."); }
    finally { setLoading(false); }
  };
  useEffect(() => { void load(); }, []);

  const visible = useMemo(() => items.filter(i => filter === "all" || i.kind === filter), [items, filter]);
  const totals = useMemo(() => items.reduce((a, i) => {
    if (i.kind === "lent") a.lent += i.remaining;
    if (i.kind === "borrowed") a.borrowed += i.remaining;
    if (i.kind === "entrusted") a.entrusted += i.remaining;
    return a;
  }, { lent: 0, borrowed: 0, entrusted: 0 }), [items]);

  const create = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget; const f = new FormData(form);
    setBusy(true); setError("");
    try {
      await api.createPeopleMoneyItem({
        person_name: String(f.get("person_name")), person_contact: String(f.get("person_contact") || "") || null,
        kind: String(f.get("kind")), amount: Number(f.get("amount")), currency: String(f.get("currency")),
        transaction_date: String(f.get("transaction_date")), due_date: String(f.get("due_date") || "") || null,
        purpose: String(f.get("purpose") || ""),
      });
      setShowCreate(false); await load();
    } catch (x) { setError(x instanceof Error ? x.message : "Could not save record."); }
    finally { setBusy(false); }
  };

  const payment = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); if (!paying) return;
    const f = new FormData(e.currentTarget); setBusy(true); setError("");
    try {
      await api.recordPeopleMoneyPayment(paying.id, { amount: Number(f.get("amount")), payment_date: String(f.get("payment_date")), note: String(f.get("note") || "") });
      setPaying(null); await load();
    } catch (x) { setError(x instanceof Error ? x.message : "Could not record payment."); }
    finally { setBusy(false); }
  };

  return <section className="people-workspace">
    <div className="people-intro panel">
      <div className="people-intro-icon"><Users size={22}/></div>
      <div><span className="eyebrow">PERSONAL MONEY LEDGER</span><h2>Keep every informal settlement clear.</h2>
        <p>Track money lent, borrowed, entrusted or transferred to another person. Transfers are recorded as completed transactions — not loans, repayments, income or expenses. Tracking only: this does not send money or change account balances.</p>
      </div>
      <button className="primary-btn" onClick={() => setShowCreate(true)}><Plus size={16}/> Add record</button>
    </div>

    <div className="people-summary-grid">
      <article className="summary-card"><div className="card-top"><span>Outstanding lent</span><span className="summary-icon green"><ArrowUpRight size={17}/></span></div><div className="big-number">{formatMoney(totals.lent)}</div><div className="card-foot">Money others need to return</div></article>
      <article className="summary-card"><div className="card-top"><span>Outstanding borrowed</span><span className="summary-icon orange"><ArrowDownLeft size={17}/></span></div><div className="big-number">{formatMoney(totals.borrowed)}</div><div className="card-foot">Money you need to repay</div></article>
      <article className="summary-card"><div className="card-top"><span>Entrusted to others</span><span className="summary-icon"><HandCoins size={17}/></span></div><div className="big-number">{formatMoney(totals.entrusted)}</div><div className="card-foot">Held temporarily by someone</div></article>
      <article className="summary-card people-net-card"><div className="card-top"><span>Net receivable</span><span className="summary-icon green"><Users size={17}/></span></div><div className="big-number">{formatMoney(totals.lent + totals.entrusted - totals.borrowed)}</div><div className="card-foot">Receivables less what you owe</div></article>
    </div>

    <section className="panel people-list-panel">
      <div className="panel-heading"><div><h3>People & settlements</h3><p>Your private record of money involving other people</p></div>
        <div className="people-toolbar"><select value={filter} onChange={e => setFilter(e.target.value as Filter)} aria-label="Filter settlement type">
          <option value="all">All records</option><option value="lent">Money lent</option><option value="borrowed">Money borrowed</option><option value="entrusted">Money entrusted</option><option value="transfer">Money transferred</option>
        </select><button className="icon-btn" onClick={() => void load()} title="Refresh"><RefreshCw size={16}/></button></div>
      </div>
      {error && <div className="form-error">{error}</div>}
      {loading ? <div className="workspace-loading"><span className="loading-spinner"/>Loading settlements…</div> : visible.length ? <div className="people-record-list">
        {visible.map(i => <article className="people-record" key={i.id}>
          <div className="people-record-avatar">{i.person_name.trim().slice(0, 1).toUpperCase()}</div>
          <div className="people-record-main"><div className="people-record-title"><b>{i.person_name}</b><span className={`people-status status-${i.status}`}>{i.status.replace("_", " ")}</span></div>
            <span className="muted small">{label(i.kind)} · {i.transaction_date}{i.due_date ? ` · Due ${i.due_date}` : ""}</span>
            <p>{i.purpose || (i.kind === "transfer" ? "Person-to-person transfer" : "No purpose added")}</p>
            {i.kind !== "transfer" && <><div className="people-progress"><span style={{ width: `${i.amount ? Math.min(100, i.paid / i.amount * 100) : 0}%` }}/></div><small className="muted">{formatMoney(i.paid, i.currency)} settled of {formatMoney(i.amount, i.currency)}</small></>}
          </div>
          <div className="people-record-amount"><b>{formatMoney(i.kind === "transfer" ? i.amount : i.remaining, i.currency)}</b><small>{i.kind === "transfer" ? "Transferred" : "Outstanding"}</small>
            {i.kind !== "transfer" && i.remaining > 0 && <button className="secondary-btn" onClick={() => setPaying(i)}>Record payment</button>}
          </div>
        </article>)}
      </div> : <div className="people-empty"><Users size={28}/><b>No records yet</b><span>Add a transfer or a money settlement to start tracking.</span><button className="secondary-btn" onClick={() => setShowCreate(true)}>Add your first record</button></div>}
    </section>

    {showCreate && <div className="people-modal-backdrop"><form className="people-modal panel" onSubmit={create}>
      <div className="panel-heading"><div><h3>New money record</h3><p>Choose transfer for a one-way payment to someone.</p></div><button type="button" className="icon-btn" onClick={() => setShowCreate(false)}>×</button></div>
      <label>Person&apos;s name<input name="person_name" placeholder="e.g. Rahul" required maxLength={120}/></label>
      <label>Contact (optional)<input name="person_contact" placeholder="Phone or email" maxLength={160}/></label>
      <div className="form-row"><label>Record type<select name="kind" defaultValue="transfer">
        <option value="transfer">I transferred money to this person</option><option value="lent">I lent money</option><option value="borrowed">I borrowed money</option><option value="entrusted">I gave money to keep</option>
      </select></label><label>Amount<input name="amount" type="number" min="0.01" step="0.01" required/></label></div>
      <div className="form-row"><label>Currency<select name="currency"><option>INR</option></select></label><label>Transfer / transaction date<input name="transaction_date" type="date" defaultValue={today()} max={today()} required/></label></div>
      <label>Purpose / notes<input name="purpose" placeholder="e.g. Sent money for dinner / shared cab" maxLength={500}/></label>
      <div className="people-modal-actions"><button type="button" className="secondary-btn" onClick={() => setShowCreate(false)}>Cancel</button><button className="primary-btn" disabled={busy}>{busy ? "Saving…" : "Save record"}</button></div>
    </form></div>}

    {paying && <div className="people-modal-backdrop"><form className="people-modal panel" onSubmit={payment}>
      <div className="panel-heading"><div><h3>Record a payment</h3><p>{paying.person_name} · {formatMoney(paying.remaining, paying.currency)} remaining</p></div><button type="button" className="icon-btn" onClick={() => setPaying(null)}>×</button></div>
      <label>Amount received / repaid<input name="amount" type="number" min="0.01" max={paying.remaining} step="0.01" required/></label>
      <label>Date<input name="payment_date" type="date" defaultValue={today()} max={today()} required/></label>
      <label>Note<input name="note" placeholder="Optional payment reference" maxLength={300}/></label>
      <div className="people-modal-actions"><button type="button" className="secondary-btn" onClick={() => setPaying(null)}>Cancel</button><button className="primary-btn" disabled={busy}>{busy ? "Saving…" : "Save payment"}</button></div>
    </form></div>}
  </section>;
}
