import React from "react";

export default function PipelineList({ items, onEdit, onRefresh, loading, error }) {
  return (
    <div className="card">
      <div className="row space-between" style={{ marginBottom: 8 }}>
        <h2 style={{ fontSize: 18, fontWeight: 700, margin: 0 }}>Pipelines</h2>
        <div className="row gap">
          <button className="btn" onClick={onRefresh}>Refresh</button>
        </div>
      </div>

      {loading && <div>Loading…</div>}
      {error && <div style={{ color: "#c00" }}>Error loading: {JSON.stringify(error)}</div>}

      {!loading && items?.length === 0 && (
        <div style={{ fontSize: 12, color: "#666" }}>
          No pipelines yet. Create a new one, or the backend seeds a default at startup.
        </div>
      )}

      <ul className="list" style={{ marginTop: items?.length ? 6 : 0 }}>
        {items.map((p) => (
          <li key={p.id} className="row" style={{ alignItems: "center" }}>
            <div>
              <div style={{ fontWeight: 600 }}>{p.name}</div>
              <div style={{ fontSize: 12, color: "#666" }}>
                {p.steps?.length || 0} steps · {p.terminal_rules?.length || 0} rules
              </div>
            </div>
            <div className="row gap" style={{ marginLeft: "auto" }}>
              <button className="btn" onClick={() => onEdit(p)}>Edit</button>
              <button className="btn btn-danger" onClick={() => onEdit({ ...p, __delete: true })}>Delete</button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
