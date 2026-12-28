import { useState, type FormEvent } from "react";
import { api, type Phase6Report } from "../../api/client";
import { formatMoney as money } from "../../shared/formatters";
import { EmptyState } from "../../shared/EmptyState";

export function ReportsWorkspace() {
  const today = new Date();
  const monthStart = new Date(today.getFullYear(), today.getMonth(), 1).toISOString().slice(0, 10);
  const [start, setStart] = useState(monthStart);
  const [end, setEnd] = useState(today.toISOString().slice(0, 10));
  const [report, setReport] = useState<Phase6Report | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  async function load() {
    setBusy(true); setError(""); setMessage("");
    try { setReport(await api.phase6Report(start, end)); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not load report."); }
    finally { setBusy(false); }
  }
  async function exportCsv() {
    try {
      const blob = await api.exportTransactions();
      const url = URL.createObjectURL(blob); const a = document.createElement("a");
      a.href = url; a.download = "smartspend-transactions.csv"; a.click(); URL.revokeObjectURL(url);
      setMessage("Transaction CSV exported.");
    } catch (e) { setError(e instanceof Error ? e.message : "Export failed."); }
  }
  async function importCsv(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError(""); setMessage("");
    const file = (e.currentTarget.elements.namedItem("csv_file") as HTMLInputElement).files?.[0];
    if (!file) return;
    try {
      const result = await api.importTransactions(file);
      await load();
      setMessage(`Imported ${result.imported}; skipped ${result.duplicates_skipped} duplicates; ${result.errors.length} row errors.`);
      if (result.errors.length) setError(result.errors.slice(0, 5).map(x => `Row ${x.row}: ${x.error}`).join(" | "));
    } catch (e2) { setError(e2 instanceof Error ? e2.message : "Import failed."); }
  }
  return <section className="panel full-panel phase6-reports">
    <div className="panel-heading"><div><h3>Financial reports & data tools</h3><p>Review your financial performance, import historical transactions and export your records.</p></div></div>
    {error && <div className="form-error" role="alert">{error}</div>}{message && <div className="form-success">{message}</div>}
    <div className="report-controls">
      <label>From<input type="date" value={start} onChange={e => setStart(e.target.value)} /></label>
      <label>To<input type="date" value={end} onChange={e => setEnd(e.target.value)} /></label>
      <button className="primary-btn" disabled={busy || !start || !end || end < start} onClick={() => void load()}>{busy ? "Loading…" : "Generate report"}</button>
      <button className="secondary-btn" onClick={() => window.print()}>Print / Save PDF</button>
    </div>
    {report && <div className="report-output">
      <div className="summary-grid">
        <div className="summary-card"><span>Income</span><div className="big-number">{money(report.income)}</div></div>
        <div className="summary-card"><span>Expenses</span><div className="big-number">{money(report.expenses)}</div></div>
        <div className="summary-card"><span>Net cash flow</span><div className="big-number">{money(report.net_cash_flow)}</div></div>
        <div className="summary-card"><span>Transactions</span><div className="big-number">{report.transaction_count}</div></div>
      </div>
      <div className="report-columns">
        <div><h4>Monthly trend</h4>{report.monthly_trend.length ? report.monthly_trend.map(x => <div className="financial-row" key={x.month}><b>{x.month}</b><span>Income {money(x.income)} · Expenses {money(x.expenses)}</span></div>) : <EmptyState title="No activity" detail="No transactions in this period." />}</div>
        <div><h4>Category spending</h4>{report.category_spending.length ? report.category_spending.map(x => <div className="financial-row" key={x.category_id}><span>{x.category_id === "uncategorized" ? "Uncategorized" : x.category_id}</span><b>{money(x.amount)}</b></div>) : <EmptyState title="No spending" detail="No expenses in this period." />}</div>
      </div>
    </div>}
    <div className="report-columns import-export">
      <div><h4>Import transactions</h4><p>Upload a UTF-8 CSV. Required columns: date, type, amount, account_id, description. Optional: currency, category_id, merchant, payment_method. Only income and expense records are imported; transfers and refunds must be managed in the transaction workflow.</p>
        <form className="financial-form" onSubmit={importCsv}><label>CSV file<input type="file" name="csv_file" accept=".csv,text/csv" required /></label><button className="primary-btn">Validate and import CSV</button></form>
      </div>
      <div><h4>Export transactions</h4><p>Download your complete transaction history as CSV for spreadsheets, backups and external analysis.</p><button className="primary-btn" onClick={() => void exportCsv()}>Export CSV</button></div>
    </div>
    <small>PDF: use “Print / Save PDF” and choose “Save as PDF” in the browser print dialog. Reports use the signed-in user&apos;s records only.</small>
  </section>;
}
