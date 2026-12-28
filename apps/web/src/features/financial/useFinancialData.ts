import { useCallback, useRef, useState } from "react";
import { api } from "../../api/client";
import type { Account, Budget, Category, Goal, Transaction } from "../../api/client";

const PAGE_SIZE = 100;

/**
 * Owns the authenticated user's financial-data lifecycle.
 * Requests are coalesced so auth callbacks cannot trigger duplicate batches.
 * A generation guard prevents stale sessions from overwriting current data.
 */
export function useFinancialData() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [isInitialLoading, setIsInitialLoading] = useState(true);
  const generation = useRef(0);
  const hasLoadedOnce = useRef(false);
  const refreshInFlight = useRef<Promise<void> | null>(null);

  const clearFinancialData = useCallback(() => {
    generation.current += 1;
    refreshInFlight.current = null;
    hasLoadedOnce.current = false;
    setIsInitialLoading(true);
    setAccounts([]);
    setCategories([]);
    setTransactions([]);
    setBudgets([]);
    setGoals([]);
  }, []);

  const refresh = useCallback(async () => {
    if (refreshInFlight.current) return refreshInFlight.current;

    const requestGeneration = ++generation.current;
    if (!hasLoadedOnce.current) setIsInitialLoading(true);

    const request = (async () => {
      try {
        const [accountResult, categoryResult, firstPage, budgetResult, goalResult] =
          await Promise.all([
            api.accounts(),
            api.categories(),
            api.transactions(`?per_page=${PAGE_SIZE}&page=1`),
            api.budgets(),
            api.goals(),
          ]);

        const pageCount = Math.ceil(firstPage.total_count / PAGE_SIZE);
        const remainingPages = await Promise.all(
          Array.from({ length: Math.max(0, pageCount - 1) }, (_, index) =>
            api.transactions(`?per_page=${PAGE_SIZE}&page=${index + 2}`),
          ),
        );
        const allTransactions = [
          ...firstPage.transactions,
          ...remainingPages.flatMap((page) => page.transactions),
        ];

        if (requestGeneration !== generation.current) return;

        setAccounts(accountResult.accounts);
        setCategories(categoryResult.categories);
        setTransactions(allTransactions);
        setBudgets(budgetResult.budgets);
        setGoals(goalResult.goals);
        hasLoadedOnce.current = true;
      } finally {
        if (requestGeneration === generation.current) {
          setIsInitialLoading(false);
        }
      }
    })();

    refreshInFlight.current = request;
    try {
      await request;
    } finally {
      if (refreshInFlight.current === request) refreshInFlight.current = null;
    }
  }, []);

  return {
    accounts, setAccounts,
    categories, setCategories,
    transactions, setTransactions,
    budgets, setBudgets,
    goals, setGoals,
    isInitialLoading,
    refresh, clearFinancialData,
  };
}
