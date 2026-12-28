import { Wallet } from "lucide-react";

export function EmptyState({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="empty-state">
      <div className="empty-icon"><Wallet size={20} /></div>
      <b>{title}</b>
      <span>{detail}</span>
    </div>
  );
}
