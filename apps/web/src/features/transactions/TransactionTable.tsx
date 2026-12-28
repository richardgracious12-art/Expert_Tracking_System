import { useMemo } from "react";
import { ArrowDownLeft, ArrowLeftRight, ArrowUpRight, Pencil, Trash2 } from "lucide-react";
import type { Account, Category, Transaction } from "../../api/client";
import { formatDate, formatMoney } from "../../shared/formatters";
import { EmptyState as Empty } from "../../shared/EmptyState";

const money = formatMoney;
const dateLabel = formatDate;

export function TransactionTable({
  items,
  accounts,
  categories,
  onDelete,
  onEdit,
}: {
  items: Transaction[];
  accounts: Account[];
  categories: Category[];
  onDelete?: (id: string) => void;
  onEdit?: (transaction: Transaction) => void;
}) {
  // Build lookup indexes once per input update instead of scanning accounts and
  // categories for every rendered transaction row (O(n + m), not O(n × m)).
  const accountNames = useMemo(
    () => new Map(accounts.map((account) => [account.id, account.name])),
    [accounts],
  );
  const categoryNames = useMemo(
    () => new Map(categories.map((category) => [category.id, category.name])),
    [categories],
  );

  if (!items.length)
    return (
      <Empty
        title="Nothing here yet"
        detail="Your transactions will appear here once you add them."
      />
    );
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>DESCRIPTION</th>
            <th>CATEGORY</th>
            <th>ACCOUNT</th>
            <th>DATE</th>
            <th className="align-right">AMOUNT</th>
            {(onDelete || onEdit) && <th />}
          </tr>
        </thead>
        <tbody>
          {items.map((t) => (
            <tr key={t.id}>
              <td>
                <div className="transaction-title">
                  <span className={`transaction-icon ${t.transaction_type}`}>
                    {t.transaction_type === "income" ? (
                      <ArrowDownLeft size={16} />
                    ) : t.transaction_type === "transfer" ? (
                      <ArrowLeftRight size={16} />
                    ) : (
                      <ArrowUpRight size={16} />
                    )}
                  </span>
                  <div>
                    <b>{t.description || t.transaction_type}</b>
                    <small>{t.merchant || t.transaction_type}</small>
                  </div>
                </div>
              </td>
              <td>
                {(t.category_id && categoryNames.get(t.category_id)) || "—"}
              </td>
              <td>
                {accountNames.get(t.account_id) || "Transfer"}
              </td>
              <td>{dateLabel(t.date)}</td>
              <td
                className={`align-right amount ${t.transaction_type === "income" || t.transaction_type === "refund" ? "income" : ""}`}
              >
                {t.transaction_type === "income" ||
                t.transaction_type === "refund"
                  ? "+"
                  : "−"}
                {money(Number(t.amount), t.currency)}
              </td>
              {(onDelete || onEdit) && (
                <td className="row-actions">
                  {onEdit && (
                    <button
                      className="icon-btn"
                      onClick={() => onEdit(t)}
                      title="Edit transaction"
                      aria-label={`Edit transaction ${t.description || t.id}`}
                      disabled={t.transaction_type === "transfer"}
                    >
                      <Pencil size={14} />
                    </button>
                  )}
                  {onDelete && (
                    <button
                      className="icon-btn danger"
                      onClick={() => onDelete(t.id)}
                      title="Delete transaction"
                      aria-label={`Delete transaction ${t.description || t.id}`}
                    >
                      <Trash2 size={15} />
                    </button>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
