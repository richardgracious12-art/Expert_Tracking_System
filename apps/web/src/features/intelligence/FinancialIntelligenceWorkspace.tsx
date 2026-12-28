import { useEffect, useState } from "react";
import { api, type FinancialForecast, type AnomalyReport } from "../../api/client";
import { formatMoney } from "../../shared/formatters";

export function FinancialIntelligenceWorkspace() {
  const [forecast, setForecast] = useState<FinancialForecast | null>(null);
  const [alerts, setAlerts] = useState<AnomalyReport | null>(null);
  const [busy, setBusy] = useState(true);
  const [problem, setProblem] = useState("");
  useEffect(() => {
    let live = true;
    Promise.all([api.financialForecast(3), api.unusualActivity(30)])
      .then(([f, a]) => { if (live) { setForecast(f); setAlerts(a); } })
      .catch((e) => { if (live) setProblem(e instanceof Error ? e.message : "Could not load financial intelligence."); })
      .finally(() => { if (live) setBusy(false); });
    return () => { live = false; };
  }, []);
  const moneyMinor = (v: number) => formatMoney(v / 100);
  if (busy) return <div className="workspace-card">Analysing your spending history…</div>;
  return <section className="workspace-stack">
    {problem && <div className="notice error">{problem}</div>}
    <div className="workspace-card">
      <div className="eyebrow">PLANNING ESTIMATE</div><h2>Expense forecast</h2>
      {!forecast?.available ? <p>{forecast?.reason || "Forecast unavailable."}</p> : <>
        <p className="muted">Based on your recent 30-day average. Estimates are not guarantees.</p>
        <div className="summary-grid">{forecast.forecast?.map((item) => <div className="summary-card" key={item.month}>
          <span>{item.month}</span><h3>{moneyMinor(item.estimated_expense_minor)}</h3>
          <small>Planning range: {moneyMinor(item.lower_minor)} – {moneyMinor(item.upper_minor)}</small>
        </div>)}</div>
        {forecast.validation && <p className="muted">Chronological backtest · MAE {moneyMinor(forecast.validation.mae_minor)} · RMSE {moneyMinor(forecast.validation.rmse_minor)} · {forecast.validation.backtest_windows} windows</p>}
        <p className="tiny-note">{forecast.interval_note}</p>
      </>}
    </div>
    <div className="workspace-card">
      <div className="eyebrow">PERSONAL SPENDING PATTERNS</div><h2>Unusual activity to review</h2>
      {!alerts?.available ? <p>{alerts?.reason || "Anomaly review unavailable."}</p> : alerts.anomalies.length === 0 ? <p>No unusual expenses were flagged in the selected period.</p> :
        alerts.anomalies.map((a, i) => <div className="list-row" key={`${a.date}-${i}`}><div><b>{a.description}</b><p className="muted">{a.date} · {a.label}</p>{a.reasons.map((r) => <p key={r}>{r}</p>)}</div><strong>{moneyMinor(a.amount_minor)}</strong></div>)}
      <p className="tiny-note">{alerts?.disclaimer || "Alerts are review prompts, not fraud determinations."}</p>
    </div>
  </section>;
}
