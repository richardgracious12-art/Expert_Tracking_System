import { useEffect, useState, type ReactNode } from "react";
import { api } from "../../api/client";

function AssistantFormattedMessage({ text }: { text: string }) {
  const renderInline = (value: string) => {
    const parts = value.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g).filter(Boolean);
    return parts.map((part, index) => {
      if (part.startsWith("**") && part.endsWith("**")) return <strong key={index}>{part.slice(2, -2)}</strong>;
      if (part.startsWith("`") && part.endsWith("`")) return <code key={index}>{part.slice(1, -1)}</code>;
      if (part.startsWith("*") && part.endsWith("*")) return <em key={index}>{part.slice(1, -1)}</em>;
      return part;
    });
  };

  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks: ReactNode[] = [];
  let paragraph: string[] = [];
  let list: string[] = [];
  let table: string[][] = [];

  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push(<p key={`p-${blocks.length}`}>{renderInline(paragraph.join(" "))}</p>);
      paragraph = [];
    }
  };
  const flushList = () => {
    if (list.length) {
      blocks.push(<ul key={`ul-${blocks.length}`}>{list.map((item, i) => <li key={i}>{renderInline(item)}</li>)}</ul>);
      list = [];
    }
  };
  const flushTable = () => {
    if (table.length) {
      const rows = table.filter(row => !row.every(cell => /^:?-{3,}:?$/.test(cell.trim())));
      if (rows.length) {
        const [head, ...body] = rows;
        blocks.push(
          <div className="assistant-table-wrap" key={`table-${blocks.length}`}>
            <table className="assistant-table">
              <thead><tr>{head.map((cell, i) => <th key={i}>{renderInline(cell.trim())}</th>)}</tr></thead>
              <tbody>{body.map((row, ri) => <tr key={ri}>{head.map((_, ci) => <td key={ci}>{renderInline((row[ci] || "").trim())}</td>)}</tr>)}</tbody>
            </table>
          </div>
        );
      }
      table = [];
    }
  };

  lines.forEach((raw, index) => {
    const line = raw.trim();
    const isTable = line.startsWith("|") && line.endsWith("|");
    if (isTable) {
      flushParagraph(); flushList();
      table.push(line.slice(1, -1).split("|"));
      return;
    }
    flushTable();
    if (!line) { flushParagraph(); flushList(); return; }
    const heading = line.match(/^#{1,3}\s+(.+)$/);
    if (heading) {
      flushParagraph(); flushList();
      blocks.push(<h4 key={`h-${index}`}>{renderInline(heading[1])}</h4>);
      return;
    }
    const bullet = line.match(/^(?:[-*•])\s+(.+)$/);
    const numbered = line.match(/^\d+[.)]\s+(.+)$/);
    if (bullet || numbered) {
      flushParagraph();
      list.push((bullet || numbered)![1]);
      return;
    }
    flushList();
    paragraph.push(line);
  });
  flushParagraph(); flushList(); flushTable();

  return <div className="assistant-formatted">{blocks.length ? blocks : <p>{text}</p>}</div>;
}

function PersonalFinancialAssistant() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Array<{role:"user"|"assistant" | "advanced"; text:string}>>([
    { role: "assistant", text: "Hi! I'm SpendMate, your personal financial assistant. Ask me about your spending, income, budgets, savings, or financial trends. I'm here to help you make smarter financial decisions!" }
  ]);
  const [busy, setBusy] = useState(false);
  const [historyKey, setHistoryKey] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState(["Where did I spend the most in the last 30 days?", "Compare this month with last month", "How can I review my budget?"]);

  // Keep a separate, bounded conversation history for each signed-in account.
  // Financial data itself is always reloaded from the authenticated backend.
  useEffect(() => {
    let active = true;
    void api.me().then((user) => {
      if (!active) return;
      const key = `smartspend_assistant_history_v1_${user.id}`;
      setHistoryKey(key);
      try {
        const saved = JSON.parse(localStorage.getItem(key) || "[]");
        if (Array.isArray(saved)) {
          const valid = saved.filter((item): item is {role:"user"|"assistant" | "advanced";text:string} =>
            item && (item.role === "user" || item.role === "assistant") && typeof item.text === "string"
          ).slice(-20);
          if (valid.length) setMessages(valid);
        }
      } catch { localStorage.removeItem(key); }
    }).catch(() => { if (active) setHistoryKey(null); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!historyKey) return;
    try { localStorage.setItem(historyKey, JSON.stringify(messages.slice(-20))); } catch { /* Storage may be unavailable or full. */ }
  }, [historyKey, messages]);

  function clearConversation() {
    setMessages([{ role: "assistant", text: "Hi! I'm SpendMate, your personal financial assistant. Ask me about your spending, income, budgets, savings, or financial trends. I'm here to help you make smarter financial decisions!" }]);
    if (historyKey) localStorage.removeItem(historyKey);
  }

  async function ask(value = question) {
    const prompt = value.trim();
    if (!prompt || busy) return;
    setQuestion("");
    setMessages(current => [...current, {role:"user",text:prompt}]);
    setBusy(true);
    try {
      const result = await api.askAssistant(
  prompt,
  messages.map(({ role, text }) => ({
    role: role === "user" ? "user" : "assistant",
    text,
  }))
);
      setMessages(current => [...current, {role:"assistant",text:result.answer}]);
      setSuggestions(result.suggestions || []);
    } catch (error) {
      const timedOut = error instanceof DOMException && (error.name === "TimeoutError" || error.name === "AbortError");
      if (timedOut) {
        // Keep the original prompt in the input so the user can retry without
        // retyping after the request deadline aborts.
        setQuestion(prompt);
      }
      setMessages(current => [...current, {
        role: "assistant",
        text: timedOut
          ? "That took too long, so I stopped the request to free resources. Your question is ready below—press Ask to try again."
          : error instanceof Error ? error.message : "I couldn't analyse your data right now. Please try again.",
      }]);
    } finally { setBusy(false); }
  }
  return <section className="workspace-stack">
    <div className="workspace-card">
      <div className="eyebrow">SMARTSPEND AI · PERSONAL FINANCIAL ASSISTANT</div>
      <h2>Ask about your money</h2>
      <p className="muted">Your personal financial companion, helping you understand your money and make smarter financial decisions. </p>
      <div className="assistant-toolbar"><button className="secondary-btn" type="button" onClick={clearConversation} disabled={busy}>Clear conversation</button></div>
      <div className="assistant-conversation" aria-live="polite">
        {messages.map((message,index) => <div className={`assistant-message ${message.role}`} key={index}><b>{message.role === "user" ? "You" : "SmartSpend AI"}</b><AssistantFormattedMessage text={message.text} /></div>)}
        {busy && <div className="assistant-message assistant"><p>Thinking…</p></div>}
      </div>
      <form className="assistant-input-row" onSubmit={event => {event.preventDefault(); void ask();}}>
        <input value={question} onChange={event => setQuestion(event.target.value)} placeholder="Ask about spending, income or trends…" maxLength={1000} aria-label="Ask your financial assistant" />
        <button className="primary-btn" disabled={busy || question.trim().length < 2}>{busy ? "Thinking…" : "Ask"}</button>
      </form>
      <div className="assistant-suggestions">{suggestions.map(item => <button className="secondary-btn" type="button" key={item} onClick={() => void ask(item)} disabled={busy}>{item}</button>)}</div>
      <p className="tiny-note">Planning insights only; not professional financial advice. The assistant only uses transactions available to your signed-in account.</p>
    </div>
  </section>;
}


export { PersonalFinancialAssistant };
