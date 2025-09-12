import React, { useEffect, useRef, useState } from "react";
import { PipelinesAPI } from "./api";
import PipelineBuilder from "./components/PipelineBuilder";
import RunPanel from "./components/RunPanel";
import { resolveApiBase } from "./env";

export default function App() {
  const [pipelines, setPipelines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editing, setEditing] = useState(null);
  const builderRef = useRef(null);

  const reload = async () => {
    setLoading(true); setError(null);
    try {
      const data = await PipelinesAPI.list(100, 0);
      setPipelines(data.items || []);
      if (editing?.id && !(data.items || []).some(p => p.id === editing.id)) setEditing(null);
    } catch (e) {
      setError(e?.message || "Failed to load pipelines");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { reload(); }, []);

  const openBuilder = (pipeline) => {
    setEditing(pipeline || {});
    setTimeout(() => builderRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 0);
  };

  return (
    <div className="page">
      <header className="page-header">
        <h1>Loan Orchestrator</h1>
        <p className="muted">Configure pipelines and run applications. API: {resolveApiBase()}</p>
      </header>

      <div className="grid-2">
        {/* Left column */}
        <div className="stack">
          <article className="card">
            <header>
              <h2>Pipelines</h2>
              <div className="toolbar">
                <button className="btn btn-ghost" onClick={() => openBuilder(null)}>＋ New</button>
                <button className="btn btn-ghost" onClick={reload}>⟳ Refresh</button>
              </div>
            </header>
            <section>
              {loading && <small>Loading…</small>}
              {error && <small className="error">Error: {error}</small>}
              {!loading && (pipelines?.length ?? 0) === 0 && (
                <small className="muted">
                  No pipelines yet. Click <em>New</em> to create one (a “default” may be auto-seeded).
                </small>
              )}
              <ul className="list" style={{ marginTop: !pipelines?.length ? 0 : ".25rem" }}>
                {pipelines.map((p) => (
                  <li key={p.id}>
                    <div className="truncate">
                      <div className="item-title">{p.name}</div>
                      <div className="muted small">
                        {p.steps?.length || 0} steps · {p.terminal_rules?.length || 0} rules
                      </div>
                    </div>
                    <div className="row gap">
                      <button className="btn" onClick={() => openBuilder(p)}>Edit</button>
                      <button
                        className="btn btn-danger"
                        onClick={async () => {
                          const ok = confirm(`Delete pipeline "${p.name}"?`);
                          if (!ok) return;
                          try { await PipelinesAPI.delete(p.id); await reload(); }
                          catch (e) { alert(e?.message || "Failed to delete"); }
                        }}
                      >
                        Delete
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          </article>

          <RunPanel pipelines={pipelines} />
        </div>

        {/* Right column */}
        <div ref={builderRef}>
          <article className="card">
            <header><h2>Pipeline Builder</h2></header>
            <section>
              {editing ? (
                <PipelineBuilder
                  selected={editing?.id ? editing : null}
                  onSaved={() => { setEditing(null); reload(); }}
                  onCancel={() => setEditing(null)}
                />
              ) : (
                <small className="muted">Select a pipeline to edit or create a new one.</small>
              )}
            </section>
          </article>
        </div>
      </div>
    </div>
  );
}
