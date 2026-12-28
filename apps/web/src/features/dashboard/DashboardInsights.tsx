import { useMemo, useState } from "react";
import { Wallet } from "lucide-react";
import type { Budget, Category, Goal, Transaction } from "../../api/client";
import { formatMoney as money } from "../../shared/formatters";

function Empty({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="empty-state">
      <div className="empty-icon"><Wallet size={20} /></div>
      <b>{title}</b>
      <span>{detail}</span>
    </div>
  );
}

function TrendChart({ transactions, period }: { transactions: Transaction[]; period: "week" | "month" | "quarter" | "year" }) {
  const today = new Date();
  const count = period === "week" ? 7 : period === "month" ? 5 : period === "quarter" ? 3 : 12;
  const buckets = Array.from({ length: count }, (_, i) => ({ label: period === "week" ? ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][(new Date(today.getFullYear(), today.getMonth(), today.getDate() - 6 + i)).getDay()] : period === "month" ? `W${i + 1}` : new Date(today.getFullYear(), (period === "quarter" ? Math.floor(today.getMonth() / 3) * 3 : 0) + i, 1).toLocaleString("en", { month: "short" }), income: 0, expense: 0 }));
  for (const transaction of transactions) {
    const d = new Date(`${transaction.date.slice(0,10)}T00:00:00`);
    let index = 0;
    if (period === "week") index = Math.floor((d.getTime() - new Date(today.getFullYear(), today.getMonth(), today.getDate() - 6).getTime()) / 86400000);
    else if (period === "month") index = Math.min(4, Math.floor((d.getDate() - 1) / 7));
    else if (period === "quarter") index = d.getMonth() - Math.floor(today.getMonth() / 3) * 3;
    else index = d.getMonth();
    if (index >= 0 && index < buckets.length) {
      if (transaction.transaction_type === "income") buckets[index].income += Number(transaction.amount);
      if (transaction.transaction_type === "expense") buckets[index].expense += Number(transaction.amount);
      if (transaction.transaction_type === "refund") buckets[index].expense -= Number(transaction.amount);
    }
  }
  const max = Math.max(1, ...buckets.flatMap((x) => [x.income, x.expense]));
  return <div className="trend-chart-wrap"><svg className="trend-chart" viewBox={`0 0 ${count * 62} 170`} role="img" aria-label="Income and expense bar chart by time period">
    {buckets.map((bucket, i) => {
      const x = i * 62 + 10;
      const incomeHeight = bucket.income / max * 112;
      const expenseHeight = Math.max(0, bucket.expense) / max * 112;
      return <g key={bucket.label}>
        <line x1={x - 2} y1="132" x2={x + 48} y2="132" stroke="#e8eeea" />
        <rect x={x + 2} y={132 - incomeHeight} width="17" height={incomeHeight} rx="4" fill="#65a88c" />
        <rect x={x + 24} y={132 - expenseHeight} width="17" height={expenseHeight} rx="4" fill="#d99566" />
        <text x={x + 21} y="153" textAnchor="middle" fontSize="10" fill="#87938b">{bucket.label}</text>
      </g>;
    })}
  </svg><div className="trend-legend"><span><i className="income-key" />Income</span><span><i className="expense-key" />Expenses</span></div></div>;
}


function donutSectorPath(startAngle: number, endAngle: number, outerRadius: number, innerRadius: number) {
  const point = (radius: number, angle: number) => {
    const radians = (angle - 90) * Math.PI / 180;
    return { x: 110 + radius * Math.cos(radians), y: 110 + radius * Math.sin(radians) };
  };
  const a = point(outerRadius, startAngle), b = point(outerRadius, endAngle);
  const c = point(innerRadius, endAngle), d = point(innerRadius, startAngle);
  const largeArc = endAngle - startAngle > 180 ? 1 : 0;
  return `M ${a.x} ${a.y} A ${outerRadius} ${outerRadius} 0 ${largeArc} 1 ${b.x} ${b.y} L ${c.x} ${c.y} A ${innerRadius} ${innerRadius} 0 ${largeArc} 0 ${d.x} ${d.y} Z`;
}
function DashboardInsights({ transactions, categories, budgets, goals, period }: { transactions: Transaction[]; categories: Category[]; budgets: Budget[]; goals: Goal[]; period: "week" | "month" | "quarter" | "year" }) {
  const { categoryTotals, totalIncome, totalExpense } = useMemo(() => {
    const categoryAmounts = new Map<string, number>();
    let income = 0;
    let expense = 0;

    // Aggregate in one pass instead of scanning the full transaction list
    // once for every category. Refunds reduce both their category and total.
    for (const transaction of transactions) {
      const amount = Number(transaction.amount) || 0;
      if (transaction.transaction_type === "income") {
        income += amount;
      } else if (transaction.transaction_type === "expense") {
        expense += amount;
        if (transaction.category_id) {
          categoryAmounts.set(
            transaction.category_id,
            (categoryAmounts.get(transaction.category_id) ?? 0) + amount,
          );
        }
      } else if (transaction.transaction_type === "refund") {
        if (transaction.category_id) {
          categoryAmounts.set(
            transaction.category_id,
            (categoryAmounts.get(transaction.category_id) ?? 0) - amount,
          );
        }
      }
    }

    const totals = categories
      .filter((category) => category.type === "expense")
      .map((category) => ({
        name: category.name,
        amount: Math.max(0, categoryAmounts.get(category.id) ?? 0),
        color: category.color || "#7c9f91",
      }))
      .filter((item) => item.amount > 0)
      .sort((a, b) => b.amount - a.amount)
      .slice(0, 6);

    return { categoryTotals: totals, totalIncome: income, totalExpense: expense };
  }, [transactions, categories]);
  const budgetRows = budgets.slice(0, 4);
  const goalRows = goals.slice(0, 3);
  const [hoveredCategory, setHoveredCategory] = useState<string | null>(null);
  const categoryTotal = categoryTotals.reduce((sum, item) => sum + item.amount, 0);
  let angleCursor = 0;
  const chartSlices = categoryTotals.map((item, index) => {
    const startAngle = angleCursor;
    const sweep = categoryTotal > 0 ? Math.min(359.99, item.amount / categoryTotal * 360) : 0;
    angleCursor += sweep;
    return { ...item, startAngle, endAngle: angleCursor, percentage: categoryTotal ? item.amount / categoryTotal * 100 : 0, color: ["#8B5CF6", "#06B6D4", "#10B981", "#F59E0B", "#F43F5E", "#3B82F6"][index % 6] };
  });
  return <div className="insights-grid">
    <section className="panel insight-panel category-insight-panel">
      <div className="panel-heading"><div><h3>Spending by category</h3><p>Explore where your money goes · selected period</p></div></div>
      {categoryTotals.length ? <div className="donut-layout premium-donut-layout">
        <div className="category-donut premium-category-donut">
          <svg viewBox="0 0 220 220" role="group" aria-label={`Expense category distribution totaling ${money(categoryTotal)}`}>
            <circle cx="110" cy="110" r="91" fill="none" stroke="#25334a" strokeWidth="22" />
            {chartSlices.map((item) => <path key={item.name} d={donutSectorPath(item.startAngle, item.endAngle, 91, 61)} fill={item.color}
              className={`donut-slice${hoveredCategory === item.name ? " is-active" : ""}`}
              tabIndex={0} role="button" aria-label={`${item.name}: ${item.percentage.toFixed(1)}%, ${money(item.amount)}`}
              onMouseEnter={() => setHoveredCategory(item.name)} onMouseLeave={() => setHoveredCategory(null)}
              onFocus={() => setHoveredCategory(item.name)} onBlur={() => setHoveredCategory(null)}
              onKeyDown={(event) => { if (event.key === "Escape") setHoveredCategory(null); }} />
            )}
          </svg>
          <div className="donut-center"><b>{money(categoryTotal)}</b><small>Total spent</small></div>
          {hoveredCategory && (() => { const item = chartSlices.find((slice) => slice.name === hoveredCategory); return item ? <div className="donut-tooltip" role="status"><span style={{ background: item.color }} /> <b>{item.name}</b><strong>{item.percentage.toFixed(1)}%</strong><small>{money(item.amount)}</small></div> : null; })()}
        </div>
        <div className="donut-legend premium-donut-legend">{chartSlices.map((item) => <div className={`legend-row${hoveredCategory === item.name ? " is-active" : ""}`} key={item.name} onMouseEnter={() => setHoveredCategory(item.name)} onMouseLeave={() => setHoveredCategory(null)}><span style={{ background: item.color }} /><b>{item.name}</b><strong>{money(item.amount)}</strong><small>{item.percentage.toFixed(1)}%</small></div>)}</div>
      </div> : <Empty title="No category spending yet" detail="Categorised expenses will appear here once you record them." />}
    </section>

    <section className="panel insight-panel">
      <div className="panel-heading"><div><h3>Income vs expenses</h3><p>Selected period comparison</p></div></div>
      <div className="comparison-chart">
        <div className="comparison-item"><div className="comparison-value">{money(totalIncome)}</div><div className="comparison-track"><span className="income-fill" style={{ width: `${totalIncome + totalExpense ? totalIncome / (totalIncome + totalExpense) * 100 : 0}%` }} /></div><small>Income</small></div>
        <div className="comparison-item"><div className="comparison-value">{money(totalExpense)}</div><div className="comparison-track"><span className="expense-fill" style={{ width: `${totalIncome + totalExpense ? totalExpense / (totalIncome + totalExpense) * 100 : 0}%` }} /></div><small>Expenses</small></div>
      </div>
      <div className="chart-footnote">Transfers are excluded from income and expense totals.</div>
    </section>
    <section className="panel insight-panel trend-panel">
      <div className="panel-heading"><div><h3>Income &amp; expense trend</h3><p>{period === "week" ? "Daily" : period === "month" ? "Weekly" : "Monthly"} movement in the selected period</p></div></div>
      <TrendChart transactions={transactions} period={period} />
    </section>
    <section className="panel insight-panel">
      <div className="panel-heading"><div><h3>Budget health</h3><p>Current budget utilisation</p></div></div>
      {budgetRows.length ? <div className="mini-list">{budgetRows.map((budget) => <div className="mini-progress" key={budget.id}>
        <div className="mini-progress-head"><b>{budget.name || "Budget"}</b><span>{Number(budget.percentage || 0).toFixed(0)}%</span></div>
        <div className="category-bar-track"><span className={budget.is_over_budget ? "over-budget-fill" : "budget-fill"} style={{ width: `${Math.min(100, Math.max(0, Number(budget.percentage || 0)))}%` }} /></div>
        <small>{money(budget.spent)} of {money(budget.amount)} · {money(budget.remaining)} left</small>
      </div>)}</div> : <Empty title="No budgets created" detail="Create a budget to start monitoring your spending." />}
    </section>
    <section className="panel insight-panel">
      <div className="panel-heading"><div><h3>Savings goals</h3><p>Your progress so far</p></div></div>
      {goalRows.length ? <div className="mini-list">{goalRows.map((goal) => <div className="mini-progress" key={goal.id}>
        <div className="mini-progress-head"><b>{goal.title}</b><span>{Number(goal.progress_percentage || 0).toFixed(0)}%</span></div>
        <div className="category-bar-track"><span className="goal-fill" style={{ width: `${Math.min(100, Math.max(0, Number(goal.progress_percentage || 0)))}%` }} /></div>
        <small>{money(goal.current_amount)} saved of {money(goal.target_amount)} · {money(goal.remaining)} to go</small>
      </div>)}</div> : <Empty title="No savings goals yet" detail="Create a savings goal to track your progress." />}
    </section>
  </div>;
}




export { DashboardInsights };
