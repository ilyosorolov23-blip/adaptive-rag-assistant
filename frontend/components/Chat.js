"use client";

import { useRef, useState } from "react";
import TraceRail from "./TraceRail";
import Sources from "./Sources";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [ingestOpen, setIngestOpen] = useState(false);
  const [ingestBusy, setIngestBusy] = useState(false);
  const [ingestResult, setIngestResult] = useState(null);
  const [ingestError, setIngestError] = useState(null);
  const fileInputRef = useRef(null);

  async function sendQuestion(question) {
    if (!question.trim() || pending) return;

    const userMsg = { role: "user", content: question };
    const assistantMsg = { role: "assistant", content: "", steps: [], sources: [], pending: true };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput("");
    setPending(true);

    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Request failed (${res.status})`);
      }

      const data = await res.json();
      setMessages((prev) => {
        const next = [...prev];
        next[next.length - 1] = {
          role: "assistant",
          content: data.answer,
          steps: data.steps || [],
          sources: data.sources || [],
          usedWebSearch: data.used_web_search,
          pending: false,
        };
        return next;
      });
    } catch (err) {
      setMessages((prev) => {
        const next = [...prev];
        next[next.length - 1] = {
          role: "assistant",
          content: `Couldn't reach the agent: ${err.message}`,
          steps: [],
          sources: [],
          error: true,
          pending: false,
        };
        return next;
      });
    } finally {
      setPending(false);
    }
  }

  async function handleIngest(e) {
    e.preventDefault();
    const files = fileInputRef.current?.files;
    if (!files || files.length === 0) return;

    setIngestBusy(true);
    setIngestError(null);
    setIngestResult(null);

    const form = new FormData();
    for (const f of files) form.append("files", f);

    try {
      const res = await fetch(`${API_URL}/ingest`, { method: "POST", body: form });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Ingest failed (${res.status})`);
      }
      const data = await res.json();
      setIngestResult(data);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (err) {
      setIngestError(err.message);
    } finally {
      setIngestBusy(false);
    }
  }

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <div>
          <div className="mono" style={styles.eyebrow}>
            adaptive · agentic rag
          </div>
          <h1 style={styles.title}>Agent Console</h1>
        </div>
        <button className="mono" style={styles.ingestButton} onClick={() => setIngestOpen((v) => !v)}>
          {ingestOpen ? "close" : "+ ingest documents"}
        </button>
      </header>

      {ingestOpen && (
        <form onSubmit={handleIngest} style={styles.ingestPanel}>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.md"
            multiple
            style={styles.fileInput}
          />
          <button className="mono" type="submit" disabled={ingestBusy} style={styles.ingestSubmit}>
            {ingestBusy ? "ingesting…" : "upload & embed"}
          </button>
          {ingestResult && (
            <span className="mono" style={styles.ingestOk}>
              ✓ {ingestResult.chunks_stored} chunks stored
              {ingestResult.images_captioned ? ` · ${ingestResult.images_captioned} images captioned` : ""}
            </span>
          )}
          {ingestError && (
            <span className="mono" style={styles.ingestErr}>
              ✕ {ingestError}
            </span>
          )}
        </form>
      )}

      <main style={styles.transcript}>
        {messages.length === 0 && (
          <div style={styles.empty}>
            <p style={styles.emptyText}>
              Ask a question about your ingested documents. Watch the rail below each answer —
              it's the actual path the graph took: retrieve, grade, maybe a web fallback,
              generate, and a self-check before it replies.
            </p>
          </div>
        )}

        {messages.map((m, i) =>
          m.role === "user" ? (
            <div key={i} style={styles.userRow}>
              <div style={styles.userBubble}>{m.content}</div>
            </div>
          ) : (
            <div key={i} style={styles.assistantRow}>
              <div style={styles.assistantCol}>
                <TraceRail steps={m.steps} pending={m.pending} />
                <div style={{ ...styles.assistantBubble, borderColor: m.error ? "var(--signal-alert)" : "var(--hairline)" }}>
                  {m.pending && !m.content ? (
                    <span className="mono" style={styles.thinking}>
                      thinking…
                    </span>
                  ) : (
                    m.content
                  )}
                </div>
                {!m.pending && <Sources sources={m.sources} />}
              </div>
            </div>
          )
        )}
      </main>

      <form
        style={styles.composer}
        onSubmit={(e) => {
          e.preventDefault();
          sendQuestion(input);
        }}
      >
        <input
          style={styles.composerInput}
          placeholder="Ask about your documents…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={pending}
        />
        <button className="mono" type="submit" style={styles.composerSend} disabled={pending || !input.trim()}>
          send
        </button>
      </form>
    </div>
  );
}

const styles = {
  page: {
    maxWidth: 760,
    margin: "0 auto",
    minHeight: "100dvh",
    display: "flex",
    flexDirection: "column",
    padding: "0 20px",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-end",
    padding: "28px 0 18px",
    borderBottom: "1px solid var(--hairline)",
  },
  eyebrow: {
    fontSize: 11,
    letterSpacing: "0.08em",
    color: "var(--ink-400)",
    marginBottom: 4,
  },
  title: {
    fontSize: 22,
    margin: 0,
    fontWeight: 600,
    letterSpacing: "-0.01em",
  },
  ingestButton: {
    background: "var(--graphite-900)",
    border: "1px solid var(--hairline-bright)",
    color: "var(--ink-100)",
    borderRadius: 8,
    padding: "8px 12px",
    fontSize: 12,
    cursor: "pointer",
  },
  ingestPanel: {
    display: "flex",
    alignItems: "center",
    gap: 12,
    flexWrap: "wrap",
    padding: "14px 0",
    borderBottom: "1px solid var(--hairline)",
  },
  fileInput: {
    fontSize: 12,
    color: "var(--ink-400)",
  },
  ingestSubmit: {
    background: "var(--signal-retrieve)",
    border: "none",
    color: "var(--graphite-950)",
    borderRadius: 8,
    padding: "8px 14px",
    fontSize: 12,
    fontWeight: 600,
    cursor: "pointer",
  },
  ingestOk: { fontSize: 12, color: "var(--signal-generate)" },
  ingestErr: { fontSize: 12, color: "var(--signal-alert)" },
  transcript: {
    flex: 1,
    padding: "24px 0 120px",
    display: "flex",
    flexDirection: "column",
    gap: 20,
  },
  empty: {
    padding: "40px 0",
  },
  emptyText: {
    color: "var(--ink-400)",
    fontSize: 14,
    lineHeight: 1.7,
    maxWidth: 520,
  },
  userRow: { display: "flex", justifyContent: "flex-end" },
  userBubble: {
    background: "var(--graphite-850)",
    border: "1px solid var(--hairline)",
    borderRadius: "12px 12px 2px 12px",
    padding: "10px 14px",
    maxWidth: "78%",
    fontSize: 14.5,
  },
  assistantRow: { display: "flex" },
  assistantCol: { maxWidth: "88%", width: "100%" },
  assistantBubble: {
    background: "var(--graphite-900)",
    border: "1px solid",
    borderRadius: "2px 12px 12px 12px",
    padding: "12px 14px",
    fontSize: 14.5,
    whiteSpace: "pre-wrap",
  },
  thinking: { color: "var(--ink-400)", fontSize: 12.5 },
  composer: {
    position: "sticky",
    bottom: 0,
    display: "flex",
    gap: 10,
    padding: "14px 0 22px",
    background: "linear-gradient(180deg, transparent, var(--graphite-950) 30%)",
  },
  composerInput: {
    flex: 1,
    background: "var(--graphite-900)",
    border: "1px solid var(--hairline-bright)",
    borderRadius: 10,
    padding: "12px 14px",
    color: "var(--ink-100)",
    fontSize: 14.5,
    outline: "none",
  },
  composerSend: {
    background: "var(--signal-generate)",
    border: "none",
    color: "var(--graphite-950)",
    borderRadius: 10,
    padding: "0 18px",
    fontSize: 13,
    fontWeight: 600,
    cursor: "pointer",
  },
};
