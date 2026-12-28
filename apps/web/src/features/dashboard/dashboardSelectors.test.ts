import { describe, expect, it } from "vitest";
import type { Account, Transaction } from "../../api/client";
import {
  getDashboardPeriodStart,
  selectDashboardTotals,
  selectPeriodTransactions,
  selectVisibleTransactions,
} from "./dashboardSelectors";

const transaction = (id: string, date: string, type: Transaction["transaction_type"], amount = 10): Transaction => ({
  id,
  date,
  transaction_type: type,
  amount,
  description: `Transaction ${id}`,
  account_id: "account-1",
  currency: "INR",
});

const account: Account = {
  id: "account-1", name: "Main", account_type: "checking", currency: "INR",
  opening_balance: 100, balance: 125, is_archived: false,
};

describe("dashboard selectors", () => {
  it("filters case-insensitively by description and merchant and sorts without mutating input", () => {
    const rows = [
      { ...transaction("older", "2026-12-01", "expense"), merchant: "Coffee Shop" },
      { ...transaction("newer", "2026-12-20", "expense"), merchant: "Market" },
    ];
    const result = selectVisibleTransactions(rows, " COFFEE ", "all");
    expect(result.map((row) => row.id)).toEqual(["older"]);
    expect(rows.map((row) => row.id)).toEqual(["older", "newer"]);
  });

  it("applies the transaction type filter", () => {
    const rows = [transaction("income", "2026-12-10", "income"), transaction("expense", "2026-12-11", "expense")];
    expect(selectVisibleTransactions(rows, "", "expense").map((row) => row.id)).toEqual(["expense"]);
  });

  it("calculates week, month, quarter and year starts from local calendar dates", () => {
    const now = new Date(2026, 11, 27, 18, 30);
    expect(getDashboardPeriodStart("week", now)).toEqual(new Date(2026, 11, 21));
    expect(getDashboardPeriodStart("month", now)).toEqual(new Date(2026, 11, 1));
    expect(getDashboardPeriodStart("quarter", now)).toEqual(new Date(2026, 9, 1));
    expect(getDashboardPeriodStart("year", now)).toEqual(new Date(2026, 0, 1));
  });

  it("includes today and excludes future transactions in a period", () => {
    const rows = [
      transaction("today", "2026-12-27", "income"),
      transaction("future", "2026-12-28", "income"),
      transaction("outside", "2026-12-20", "income"),
    ];
    expect(selectPeriodTransactions(rows, "week", new Date(2026, 11, 27, 18)).map((row) => row.id)).toEqual(["today"]);
  });

  it("returns account balance, income, expense and net cash flow totals", () => {
    const totals = selectDashboardTotals(
      [account],
      [transaction("in", "2026-12-27", "income", 50), transaction("out", "2026-12-27", "expense", 20)],
    );
    expect(totals).toEqual({ totalBalance: 125, income: 50, expense: 20, netCashFlow: 30 });
  });
});
