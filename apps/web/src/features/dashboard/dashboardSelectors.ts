import type { Account, Transaction } from "../../api/client";

export type DashboardPeriod = "week" | "month" | "quarter" | "year";
export type TransactionFilter = "all" | "income" | "expense" | "transfer";

/** Pure transaction search/filter/sort used by the transactions workspace. */
export function selectVisibleTransactions(
  transactions: readonly Transaction[],
  query: string,
  filter: TransactionFilter,
): Transaction[] {
  const normalizedQuery = query.trim().toLocaleLowerCase();
  return transactions
    .filter((transaction) => {
      const searchable = `${transaction.description} ${transaction.merchant || ""}`.toLocaleLowerCase();
      return searchable.includes(normalizedQuery);
    })
    .filter((transaction) => filter === "all" || transaction.transaction_type === filter)
    .slice()
    .sort((left, right) => new Date(right.date).getTime() - new Date(left.date).getTime());
}

/** Returns the inclusive calendar-day start for the selected dashboard period. */
export function getDashboardPeriodStart(period: DashboardPeriod, now = new Date()): Date {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (period === "week") start.setDate(start.getDate() - 6);
  else if (period === "month") start.setDate(1);
  else if (period === "quarter") start.setMonth(Math.floor(start.getMonth() / 3) * 3, 1);
  else start.setMonth(0, 1);
  return start;
}

/** Filters using local calendar dates to avoid UTC-midnight date shifts. */
export function selectPeriodTransactions(
  transactions: readonly Transaction[],
  period: DashboardPeriod,
  now = new Date(),
): Transaction[] {
  const periodStart = getDashboardPeriodStart(period, now);
  const endOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
  return transactions.filter((transaction) => {
    const date = new Date(`${transaction.date.slice(0, 10)}T00:00:00`);
    return date >= periodStart && date < endOfToday;
  });
}

export function selectDashboardTotals(
  accounts: readonly Account[],
  periodTransactions: readonly Transaction[],
) {
  const totalBalance = accounts.reduce((sum, account) => sum + Number(account.balance || 0), 0);
  const income = periodTransactions
    .filter((transaction) => transaction.transaction_type === "income")
    .reduce((sum, transaction) => sum + Number(transaction.amount), 0);
  const expense = periodTransactions
    .filter((transaction) => transaction.transaction_type === "expense")
    .reduce((sum, transaction) => sum + Number(transaction.amount), 0);
  return { totalBalance, income, expense, netCashFlow: income - expense };
}
