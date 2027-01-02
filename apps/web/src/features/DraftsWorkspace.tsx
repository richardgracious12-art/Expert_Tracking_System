import { useCallback, useEffect, useState } from "react";
import { Archive, FilePlus2, RefreshCw, Save, Trash2 } from "lucide-react";
import { api, TransactionDraft } from "../api/client";

export default function DraftsWorkspace() {
  const [drafts, setDrafts] = useState<TransactionDraft[]>([]);
  const [title, setTitle] = useState("");
  const [draftType, setDraftType] = useState<"expense" | "income" | "transfer">("expense");
  const [data, setData] = useState("{\n  \"description\": \"\",\n  \"amount\": \"\",\n  \"date\": \"\"\n}");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setBusy(true);
    try { setDrafts(await api.drafts()); setMessage(""); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not load drafts."); }
    finally { setBusy(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const reset = () => {
    setEditingId(null); setTitle(""); setDraftType("expense");
    setData("{\n  \"description\": \"\",\n  \"amount\": \"\",\n  \"date\": \"\"\n}");
  };
  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    let parsed: Record<string, unknown>;
    try { parsed = JSON.parse(data) as Record<string, unknown>; }
    catch { setMessage("Draft details must be valid JSON."); return; }
    setBusy(true);
    try {
      const payload = { title: title.trim() || "Untitled draft", draft_type: draftType, data: parsed };
      if (editingId) await api.updateDraft(editingId, payload);
      else await api.createDraft(payload);
      reset(); await load(); setMessage("Draft saved securely.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not save draft."); }
    finally { setBusy(false); }
  };
  const edit = (draft: TransactionDraft) => {
    setEditingId(draft.id); setTitle(draft.title); setDraftType(draft.draft_type);
    setData(JSON.stringify(draft.data, null, 2));
  };
  const remove = async (id: string) => {
    if (!window.confirm("Delete this saved draft?")) return;
    setBusy(true);
    try { await api.deleteDraft(id); await load(); setMessage("Draft deleted."); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not delete draft."); }
    finally { setBusy(false); }
  };

  return <section className="panel full-panel">
    <div className="panel-heading"><div><span className="eyebrow">PRIVATE WORKSPACE</span><h2>Saved transaction drafts</h2><p>Save unfinished entries and return to them later. Drafts are private to your account.</p></div><button className="secondary-btn" type="button" onClick={() => void load()} disabled={busy}><RefreshCw size={16}/> Refresh</button></div>
    <form className="financial-form" onSubmit={save}>
      <div className="form-grid">
        <label>Draft name<input value={title} onChange={e => setTitle(e.target.value)} maxLength={160} placeholder="e.g. Weekend groceries"/></label>
        <label>Transaction type<select value={draftType} onChange={e => setDraftType(e.target.value as typeof draftType)}><option value="expense">Expense</option><option value="income">Income</option><option value="transfer">Transfer</option></select></label>
      </div>
      <label>Draft details (JSON)<textarea value={data} onChange={e => setData(e.target.value)} rows={6} spellCheck={false}/></label>
      <div className="form-actions"><button className="primary-btn" type="submit" disabled={busy}><Save size={16}/>{editingId ? "Update draft" : "Save draft"}</button>{editingId && <button className="secondary-btn" type="button" onClick={reset}>Cancel edit</button>}</div>
    </form>
    {message && <p role="status" className="notice">{message}</p>}
    <div className="draft-list">{drafts.length === 0 ? <div className="empty-state"><FilePlus2 size={24}/><b>No saved drafts yet</b><span>Your unfinished transaction entries will appear here.</span></div> : drafts.map(draft => <article className="draft-row" key={draft.id}><div className="draft-copy"><b>{draft.title}</b><span>{draft.draft_type} · Updated {new Date(draft.updated_at).toLocaleString()}</span><code>{JSON.stringify(draft.data)}</code></div><div className="draft-actions"><button className="secondary-btn" type="button" onClick={() => edit(draft)}><Archive size={15}/> Edit</button><button className="icon-btn" type="button" aria-label={`Delete ${draft.title}`} onClick={() => void remove(draft.id)}><Trash2 size={16}/></button></div></article>)}</div>
  </section>;
}
