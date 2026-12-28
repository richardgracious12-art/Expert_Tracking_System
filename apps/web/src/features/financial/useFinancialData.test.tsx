import { act, renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  accounts: vi.fn(),
  categories: vi.fn(),
  transactions: vi.fn(),
  budgets: vi.fn(),
  goals: vi.fn(),
}));

vi.mock("../../api/client", () => ({ api: mocks }));

import { useFinancialData } from "./useFinancialData";

describe("useFinancialData", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.accounts.mockResolvedValue({ accounts: [{ id: "account-1" }] });
    mocks.categories.mockResolvedValue({ categories: [{ id: "category-1" }] });
    mocks.transactions.mockResolvedValue({
      transactions: [{ id: "transaction-1" }],
      total_count: 1,
    });
    mocks.budgets.mockResolvedValue({ budgets: [{ id: "budget-1" }] });
    mocks.goals.mockResolvedValue({ goals: [{ id: "goal-1" }] });
  });

  it("loads all financial resources as one coordinated refresh", async () => {
    const { result } = renderHook(() => useFinancialData());

    await act(async () => {
      await result.current.refresh();
    });

    expect(result.current.accounts).toHaveLength(1);
    expect(result.current.categories).toHaveLength(1);
    expect(result.current.transactions).toHaveLength(1);
    expect(result.current.budgets).toHaveLength(1);
    expect(result.current.goals).toHaveLength(1);
  });

  it("loads every transaction page in parallel after the first page", async () => {
    mocks.transactions
      .mockResolvedValueOnce({ transactions: [{ id: "tx-1" }], total_count: 201 })
      .mockResolvedValueOnce({ transactions: [{ id: "tx-2" }], total_count: 201 })
      .mockResolvedValueOnce({ transactions: [{ id: "tx-3" }], total_count: 201 });

    const { result } = renderHook(() => useFinancialData());
    await act(async () => {
      await result.current.refresh();
    });

    expect(mocks.transactions).toHaveBeenCalledTimes(3);
    expect(result.current.transactions.map((item) => item.id)).toEqual([
      "tx-1", "tx-2", "tx-3",
    ]);
  });

  it("clears every financial resource on sign-out", async () => {
    const { result } = renderHook(() => useFinancialData());
    await act(async () => {
      await result.current.refresh();
    });

    act(() => result.current.clearFinancialData());

    expect(result.current.accounts).toEqual([]);
    expect(result.current.categories).toEqual([]);
    expect(result.current.transactions).toEqual([]);
    expect(result.current.budgets).toEqual([]);
    expect(result.current.goals).toEqual([]);
  });

  it("does not allow an older refresh to overwrite state after it is cleared", async () => {
    let finishAccounts!: (value: { accounts: { id: string }[] }) => void;
    mocks.accounts.mockReturnValueOnce(new Promise((resolve) => {
      finishAccounts = resolve;
    }));

    const { result } = renderHook(() => useFinancialData());
    let pending!: Promise<void>;
    act(() => {
      pending = result.current.refresh();
    });
    act(() => result.current.clearFinancialData());

    await act(async () => {
      finishAccounts({ accounts: [{ id: "stale-account" }] });
      await pending;
    });

    expect(result.current.accounts).toEqual([]);
    expect(result.current.categories).toEqual([]);
    expect(result.current.transactions).toEqual([]);
  });
});
