"use client";

const NODE_META = {
  retrieve: { label: "retrieve", color: "var(--signal-retrieve)", note: "fetch top-K chunks" },
  grade_documents: { label: "grade docs", color: "var(--signal-grade)", note: "keep only relevant chunks" },
  web_search: { label: "web search", color: "var(--signal-web)", note: "Tavily fallback" },
  generate: { label: "generate", color: "var(--signal-generate)", note: "write + self-check" },
};

function nodeMeta(step) {
  return NODE_META[step] || { label: step, color: "var(--ink-600)", note: "" };
}

export default function TraceRail({ steps, pending }) {
  if (!steps || steps.length === 0) {
    return pending ? (
      <div style={styles.wrap}>
        <div style={styles.pendingDot} />
        <span className="mono" style={styles.pendingText}>
          entering graph…
        </span>
      </div>
    ) : null;
  }

  return (
    <div style={styles.wrap}>
      {steps.map((step, i) => {
        const meta = nodeMeta(step);
        const isLoop = i > 0 && steps[i - 1] === step;
        const isLast = i === steps.length - 1;
        return (
          <div key={i} style={styles.segment}>
            {i > 0 && (
              <span
                className="mono"
                style={{ ...styles.connector, color: isLoop ? "var(--signal-alert)" : "var(--hairline-bright)" }}
                title={isLoop ? "retried" : undefined}
              >
                {isLoop ? "↺" : "→"}
              </span>
            )}
            <span
              className="mono"
              style={{
                ...styles.node,
                borderColor: meta.color,
                color: meta.color,
                boxShadow: isLast && pending ? `0 0 0 3px ${meta.color}22` : "none",
              }}
              title={meta.note}
            >
              <span style={{ ...styles.dot, background: meta.color }} />
              {meta.label}
            </span>
          </div>
        );
      })}
      {pending && (
        <div style={styles.segment}>
          <span className="mono" style={{ ...styles.connector, color: "var(--hairline-bright)" }}>
            →
          </span>
          <span className="mono" style={{ ...styles.node, ...styles.pendingNode }}>
            <span style={{ ...styles.dot, background: "var(--ink-600)" }} />
            …
          </span>
        </div>
      )}
    </div>
  );
}

const styles = {
  wrap: {
    display: "flex",
    flexWrap: "wrap",
    alignItems: "center",
    gap: 2,
    padding: "6px 0",
  },
  segment: {
    display: "flex",
    alignItems: "center",
  },
  connector: {
    fontSize: 13,
    margin: "0 4px",
    lineHeight: 1,
  },
  node: {
    display: "inline-flex",
    alignItems: "center",
    gap: 6,
    fontSize: 11,
    letterSpacing: "0.02em",
    padding: "4px 9px",
    borderRadius: 999,
    border: "1px solid",
    background: "var(--graphite-900)",
    whiteSpace: "nowrap",
  },
  pendingNode: {
    borderColor: "var(--hairline-bright)",
    color: "var(--ink-400)",
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: "50%",
    flex: "none",
  },
  pendingDot: {
    width: 6,
    height: 6,
    borderRadius: "50%",
    background: "var(--ink-600)",
  },
  pendingText: {
    fontSize: 11,
    color: "var(--ink-400)",
  },
};
