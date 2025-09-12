import React, { useEffect, useState } from "react";
import { ApplicationsAPI, PipelinesAPI, RunsAPI } from "../api";

function StatusBadge({ passed }) {
  return (
    <span className={`badge ${passed ? "success" : "danger"}`}>
      {passed ? "passed" : "failed"}
    </span>
  );
}

export default function RunPanel() {
  const [apps, setApps] = useState([]);
  const [pipes, setPipes] = useState([]);
  const [appId, setAppId] = useState("");
  const [pipeId, setPipeId] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setError("");
    try {
      const [a, p] = await Promise.all([ApplicationsAPI.list(), PipelinesAPI.list()]);
      const appItems = a?.items ?? [];
      const pipeItems = p?.items ?? [];
      setApps(appItems);
      setPipes(pipeItems);
      if (!appId && appItems.length) setAppId(appItems[0].id);
      if (!pipeId && pipeItems.length) setPipeId(pipeItems[0].id);
    } catch (e) {
      setError(e?.message || "Failed to load data");
    }
  };

  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);

  const run = async () => {
    setResult(null);
    setError("");
    if (!appId || !pipeId) {
      setError("Select both an application and a pipeline.");
      return;
    }
    setLoading(true);
    try {
      const r = await RunsAPI.create({ application_id: appId, pipeline_id: pipeId });
      setResult(r);
    } catch (e) {
      let msg = e?.message || "Run failed";
      const details = e?.payload?.error?.details || e?.payload?.detail;
      if (Array.isArray(details) && details.length) {
        msg += `: ${details[0]?.msg || JSON.stringify(details[0])}`;
      }
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  // helper to normalize status to a css-friendly class name
  const statusClass = (s) => String(s || "").toLowerCase();

  return (
    <div className="card">
      <header><h2>Run Panel</h2></header>
      <section>
        <div className="section-title">Inputs</div>
        <div className="form-section">
          <label className="label">
            application_id
            <select className="input" value={appId} onChange={(e) => setAppId(e.target.value)}>
              {apps.map((a) => (
                <option key={a.id} value={a.id} title={`${a.applicant_name} — ${a.id}`}>
                  {`${a.applicant_name} — ${a.id}`}
                </option>
              ))}
            </select>
          </label>

          <label className="label">
            pipeline
            <select className="input" value={pipeId} onChange={(e) => setPipeId(e.target.value)}>
              {pipes.map((p) => (
                <option key={p.id} value={p.id} title={`${p.name} — ${p.id}`}>
                  {`${p.name} — ${p.id}`}
                </option>
              ))}
            </select>
          </label>

          <div style={{ display: "flex", gap: ".6rem", marginTop: ".5rem" }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={run}
              disabled={loading || !appId || !pipeId}
            >
              {loading ? "Running…" : "Run"}
            </button>
            <button type="button" className="btn" onClick={load}>
              Refresh lists
            </button>
          </div>
        </div>

        {error && <div className="badge danger" style={{ display: "inline-flex" }}>{error}</div>}

        {result && !error && (
          <>
            <div className="result-title">RESULT</div>
            <div className="form-section">
              <div style={{ display: "flex", alignItems: "center", gap: ".6rem", marginBottom: ".4rem" }}>
                <div className="final-status-label">Final status</div>
                <div className={`final-status-pill ${statusClass(result.final_status)}`}>
                  {result.final_status}
                </div>
              </div>

              {(result.step_results || []).map((sr, i) => (
                <div key={i} className="result-card">
                  <div className="result-head">
                    <div style={{ fontWeight: 700 }}>{sr.step_name}</div>
                    <StatusBadge passed={!!sr.passed} />
                  </div>
                  <div className="result-body">
                    <pre>{JSON.stringify(sr.details, null, 2)}</pre>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
