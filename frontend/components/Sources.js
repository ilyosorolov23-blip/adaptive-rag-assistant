"use client";

import { useState } from "react";

export default function Sources({ sources }) {
  const [open, setOpen] = useState(false);
  if (!sources || sources.length === 0) return null;

  const docSources = sources.filter((s) => s.origin !== "web");
  const webSources = sources.filter((s) => s.origin === "web");

  return (
    <div style={styles.wrap}>
      <button className="mono" style={styles.toggle} onClick={() => setOpen((v) => !v)}>
        {open ? "▾" : "▸"} {sources.length} source{sources.length !== 1 ? "s" : ""}
        {webSources.length > 0 && <span style={styles.webFlag}> · web used</span>}
      </button>
      {open && (
        <div style={styles.list}>
          {docSources.map((s, i) => (
            <div key={`d${i}`} style={styles.item}>
              <span className="mono" style={{ ...styles.tag, borderColor: "var(--signal-retrieve)", color: "var(--signal-retrieve)" }}>
                doc
              </span>
              <div>
                <div className="mono" style={styles.itemTitle}>
                  {s.source}
                  {s.page ? ` · p.${s.page}` : ""}
                </div>
                <div style={styles.itemBody}>{s.content}</div>
              </div>
            </div>
          ))}
          {webSources.map((s, i) => (
            <div key={`w${i}`} style={styles.item}>
              <span className="mono" style={{ ...styles.tag, borderColor: "var(--signal-web)", color: "var(--signal-web)" }}>
                web
              </span>
              <div>
                <div className="mono" style={styles.itemTitle}>
                  {s.source}
                </div>
                <div style={styles.itemBody}>{s.content}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const styles = {
  wrap: { marginTop: 8 },
  toggle: {
    background: "none",
    border: "none",
    color: "var(--ink-400)",
    fontSize: 11.5,
    cursor: "pointer",
    padding: "2px 0",
  },
  webFlag: { color: "var(--signal-web)" },
  list: {
    display: "flex",
    flexDirection: "column",
    gap: 8,
    marginTop: 8,
    borderLeft: "2px solid var(--hairline)",
    paddingLeft: 12,
  },
  item: {
    display: "flex",
    gap: 8,
    alignItems: "flex-start",
  },
  tag: {
    fontSize: 10,
    border: "1px solid",
    borderRadius: 4,
    padding: "1px 5px",
    flex: "none",
    marginTop: 2,
  },
  itemTitle: {
    fontSize: 11.5,
    color: "var(--ink-100)",
  },
  itemBody: {
    fontSize: 12.5,
    color: "var(--ink-400)",
    marginTop: 2,
    lineHeight: 1.5,
  },
};
