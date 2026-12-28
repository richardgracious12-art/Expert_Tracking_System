import { useEffect, useMemo, useState } from "react";
import { getToken } from "../api/client";
import { Activity, BrainCircuit, Calculator, ChevronRight, Gauge, PiggyBank, ShieldCheck, Sparkles, Target, TrendingUp } from "lucide-react";

type FinancialHealth = { score?: number | null; label?: string; components?: Record<string, number | string>; assumptions?: string[] };
type SpendingCluster = { cluster: number; transaction_count: number; average_amount: number };
type SpendingClusters = { message?: string; clusters?: SpendingCluster[] };
type ScenarioResult = { projected_savings: number; monthly_surplus: number };
type Section = "overview" | "planner" | "patterns" | "calculators";
const API = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
async function request<T>(path: string, body?: unknown, method?: string): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    method: method || (body ? "POST" : "GET"),
    headers: { Authorization: `Bearer ${getToken()}`, "Content-Type": "application/json" },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });
  const data: unknown = response.status === 204 ? undefined : await response.json().catch(() => undefined);
  if (!response.ok) {
    const detail = typeof data === "object" && data !== null && "detail" in data ? String(data.detail) : "Request failed";
    throw new Error(detail);
  }
  return data as T;
}
const sections: { id: Section; label: string; icon: typeof Gauge; description: string }[] = [
  { id: "overview", label: "Health overview", icon: Gauge, description: "Your financial wellness at a glance" },
  { id: "planner", label: "What-if planner", icon: TrendingUp, description: "Explore practical changes" },
  { id: "patterns", label: "Spending patterns", icon: BrainCircuit, description: "Understand your spending groups" },
  { id: "calculators", label: "Money calculators", icon: Calculator, description: "Plan savings and emergency funds" },
];
const number = (value: string) => Math.max(0, Number(value) || 0);
const inr = (value: number) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(Number.isFinite(value) ? value : 0);

export default function AdvancedFeatures() {
  const [section, setSection] = useState<Section>("overview");
  const [health, setHealth] = useState<FinancialHealth | null>(null);
  const [clusters, setClusters] = useState<SpendingClusters | null>(null);
  const [income, setIncome] = useState("50000");
  const [expense, setExpense] = useState("35000");
  const [saving, setSaving] = useState<ScenarioResult | null>(null);
  const [months, setMonths] = useState("12");
  const [monthlySpend, setMonthlySpend] = useState("35000");
  const [fundMonths, setFundMonths] = useState("6");
  const [debt, setDebt] = useState("100000");
  const [payment, setPayment] = useState("10000");
  const [rate, setRate] = useState("12");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      request<FinancialHealth>("/advanced/financial-health"),
      request<SpendingClusters>("/advanced/spending-clusters"),
    ]).then(([h, c]) => {
      if (!active) return;
      setHealth(h); setClusters(c);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof Error ? cause.message : "Could not load advanced tools.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const emergencyFund = useMemo(() => number(monthlySpend) * number(fundMonths), [monthlySpend, fundMonths]);
  const debtMonths = useMemo(() => {
    const balance = number(debt), monthlyPayment = number(payment), monthlyRate = number(rate) / 1200;
    if (!balance || !monthlyPayment) return 0;
    if (monthlyRate > 0 && monthlyPayment <= balance * monthlyRate) return Infinity;
    if (!monthlyRate) return Math.ceil(balance / monthlyPayment);
    return Math.ceil(-Math.log(1 - balance * monthlyRate / monthlyPayment) / Math.log(1 + monthlyRate));
  }, [debt, payment, rate]);
  const runScenario = async () => {
    setError(""); setSaving(null);
    try {
      const result = await request<ScenarioResult>("/advanced/scenario", {
        monthly_income: number(income), monthly_expenses: number(expense),
        income_change_pct: 0, expense_change_pct: -10, months: Math.min(60, Math.max(1, number(months))),
        one_time_savings: 0,
      });
      setSaving(result);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not run scenario."); }
  };
  return <section className="workspace-stack advanced-workspace">
    <div className="section-heading advanced-heading"><div><span className="eyebrow">SMARTSPEND INTELLIGENCE</span><h2>Advanced financial studio</h2><p>Understand your financial health, test decisions and build stronger money habits.</p></div><span className="advanced-status"><span /> PERSONAL WORKSPACE</span></div>
    <div className="advanced-layout">
      <aside className="advanced-nav" aria-label="Advanced tools sections">
        {sections.map(({ id, label, icon: Icon, description }) => <button key={id} className={section === id ? "advanced-nav-item active" : "advanced-nav-item"} onClick={() => setSection(id)}><span className="advanced-nav-icon"><Icon size={18}/></span><span><b>{label}</b><small>{description}</small></span><ChevronRight size={16}/></button>)}
      </aside>
      <div className="advanced-content">
        {error && <div className="notice error" role="alert">{error}</div>}
        {loading && <div className="panel workspace-loading" role="status">Loading your advanced financial insights…</div>}
        {!loading && section === "overview" && <>
          <div className="advanced-welcome"><div><span className="eyebrow">YOUR FINANCIAL WELLNESS</span><h3>A clearer picture of your money.</h3><p>Your health indicator combines available financial signals. Use it as a guide, not a credit score or financial diagnosis.</p></div><div className="health-gauge"><strong>{health?.score ?? "—"}</strong><span>/ 100</span></div></div>
          <div className="advanced-card-grid">
            <article className="panel advanced-stat-card"><span className="stat-icon"><ShieldCheck size={20}/></span><small>Health status</small><h3>{health?.label || "Not available"}</h3><p>Based on the data currently available in your account.</p></article>
            <article className="panel advanced-stat-card"><span className="stat-icon"><Activity size={20}/></span><small>Spending groups</small><h3>{clusters?.clusters?.length ?? 0}</h3><p>Patterns identified from your transaction history.</p></article>
            <article className="panel advanced-stat-card"><span className="stat-icon"><Sparkles size={20}/></span><small>Planning horizon</small><h3>Up to 60 months</h3><p>Explore longer-term what-if scenarios.</p></article>
          </div>
          <div className="panel advanced-detail-panel"><h3>Health indicators</h3>{Object.entries(health?.components || {}).length ? Object.entries(health!.components!).map(([key, value]) => <div className="health-row" key={key}><span>{key.replace(/_/g, " ")}</span><b>{String(value)}{typeof value === "number" ? "%" : ""}</b></div>) : <p className="muted">No component breakdown is available yet.</p>}{health?.assumptions?.length ? <div className="advanced-note"><b>How to read this</b>{health.assumptions.map((item) => <p key={item}>{item}</p>)}</div> : null}</div>
        </>}
        {!loading && section === "planner" && <div className="panel advanced-detail-panel"><span className="eyebrow">DECISION SUPPORT</span><h3>What-if planner</h3><p>Estimate the effect of reducing monthly expenses by 10%. Change the inputs to model your own situation.</p><div className="advanced-form-grid"><label>Monthly income (₹)<input type="number" min="0" value={income} onChange={e=>setIncome(e.target.value)}/></label><label>Monthly expenses (₹)<input type="number" min="0" value={expense} onChange={e=>setExpense(e.target.value)}/></label><label>Planning period (months)<input type="number" min="1" max="60" value={months} onChange={e=>setMonths(e.target.value)}/></label></div><button className="primary-btn" onClick={runScenario}> <TrendingUp size={16}/> Run simulation</button>{saving && <div className="scenario-result"><div><small>Projected savings</small><strong>{inr(saving.projected_savings)}</strong></div><div><small>Monthly surplus</small><strong>{inr(saving.monthly_surplus)}</strong></div></div>}<p className="advanced-footnote">Illustrative projection only. Actual outcomes depend on income stability, timing and unexpected costs.</p></div>}
        {!loading && section === "patterns" && <div className="panel advanced-detail-panel"><span className="eyebrow">BEHAVIOUR & TRENDS</span><h3>Spending patterns</h3><p>{clusters?.message || "Transaction clustering groups similar spending behaviour when sufficient history is available."}</p>{clusters?.clusters?.length ? <div className="pattern-list">{clusters.clusters.map(c=><div className="pattern-row" key={c.cluster}><span className="pattern-badge">0{c.cluster+1}</span><div><b>Spending group {c.cluster+1}</b><small>{c.transaction_count} transactions</small></div><strong>{inr(c.average_amount)}<small>average</small></strong></div>)}</div> : <div className="advanced-empty"><BrainCircuit size={28}/><b>More history creates better patterns</b><p>Add and categorise transactions to make this analysis more useful.</p></div>}</div>}
        {!loading && section === "calculators" && <div className="calculator-stack">
          <div className="panel advanced-detail-panel"><span className="eyebrow">SAFETY NET</span><h3><PiggyBank size={19}/> Emergency fund planner</h3><p>Estimate a reserve based on essential monthly spending and the number of months you want covered.</p><div className="advanced-form-grid"><label>Essential monthly expenses (₹)<input type="number" min="0" value={monthlySpend} onChange={e=>setMonthlySpend(e.target.value)}/></label><label>Months of cover<select value={fundMonths} onChange={e=>setFundMonths(e.target.value)}><option value="3">3 months</option><option value="6">6 months</option><option value="9">9 months</option><option value="12">12 months</option></select></label></div><div className="calculator-result"><small>Suggested emergency reserve</small><strong>{inr(emergencyFund)}</strong></div></div>
          <div className="panel advanced-detail-panel"><span className="eyebrow">DEBT REPAYMENT ESTIMATE</span><h3><Target size={19}/> Debt payoff calculator</h3><p>Estimate how long repayment may take with a fixed monthly payment and an assumed annual interest rate.</p><div className="advanced-form-grid"><label>Outstanding balance (₹)<input type="number" min="0" value={debt} onChange={e=>setDebt(e.target.value)}/></label><label>Monthly payment (₹)<input type="number" min="0" value={payment} onChange={e=>setPayment(e.target.value)}/></label><label>Annual interest rate (%)<input type="number" min="0" max="100" step="0.1" value={rate} onChange={e=>setRate(e.target.value)}/></label></div><div className="calculator-result"><small>Estimated payoff time</small><strong>{debtMonths === Infinity ? "Payment too low to reduce balance" : debtMonths ? `${debtMonths} months` : "Enter a balance and payment"}</strong></div><p className="advanced-footnote">Estimate excludes fees, changing rates and lender-specific repayment rules.</p></div>
        </div>}
      </div>
    </div>
  </section>;
}
