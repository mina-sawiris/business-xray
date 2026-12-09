// Minimal chat component for your React site. Not styled, not tested in a browser: adapt freely.
// Usage: <ChatBox apiUrl="https://your-backend.example.com" sellerId={optionalSellerId} />
import { useState } from "react";

export default function ChatBox({ apiUrl, sellerId = null }) {
  const [messages, setMessages] = useState([]); // { role: "user" | "assistant", content, evidence? }
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function send() {
    const text = input.trim();
    if (!text || loading) return;

    // Only plain text turns are sent back as history (the server ignores anything else).
    const history = messages.slice(-10).map(({ role, content }) => ({ role, content }));
    setMessages((m) => [...m, { role: "user", content: text }]);
    setInput("");
    setLoading(true);
    setError("");

    try {
      const res = await fetch(`${apiUrl}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history, seller_id: sellerId }),
      });
      if (!res.ok) {
        throw new Error(res.status === 429 ? "Too many requests, wait a minute." : "The assistant is unavailable.");
      }
      const data = await res.json();
      setMessages((m) => [...m, { role: "assistant", content: data.answer, evidence: data.tool_calls }]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 720, margin: "0 auto" }}>
      {messages.map((m, i) => (
        <div key={i} style={{ margin: "12px 0", textAlign: m.role === "user" ? "right" : "left" }}>
          {/* dir="auto" lets Arabic and English messages each take their own direction */}
          <div dir="auto" style={{ whiteSpace: "pre-wrap" }}>{m.content}</div>
          {m.evidence?.length > 0 && (
            <details style={{ fontSize: 12, opacity: 0.7 }}>
              <summary>Evidence ({m.evidence.length} tool calls)</summary>
              {m.evidence.map((t, j) => (
                <div key={j}>{t.name}({JSON.stringify(t.arguments)}) {t.ok ? "ok" : "failed: " + t.error}</div>
              ))}
            </details>
          )}
        </div>
      ))}
      {loading && <div>Thinking...</div>}
      {error && <div role="alert">{error}</div>}
      <input
        dir="auto"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && send()}
        placeholder="Ask about your customers' problems..."
        style={{ width: "100%" }}
      />
    </div>
  );
}
