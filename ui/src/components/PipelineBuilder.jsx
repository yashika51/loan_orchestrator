import React, { useEffect, useState } from "react";
import { PipelinesAPI } from "../api";
import RuleEditor from "./RuleEditor";

const parseNumber = (v) => {
  if (typeof v === "number") return v;
  if (v == null) return undefined;
  const n = Number(String(v).replace(",", "."));
  return Number.isFinite(n) ? n : undefined;
};

export default function PipelineBuilder({ selected, onSaved, onCancel }) {
  const [name, setName] = useState(selected?.name || `pipeline-${Date.now()}`);
  const [steps, setSteps] = useState(
    selected?.steps || [
      { name: "dti_rule", params: { max_dti: 0.4 } },
      { name: "amount_policy", params: { caps: { ES: 30000, FR: 25000, DE: 35000, OTHER: 20000 } } },
      { name: "sentiment_check", params: {} },
      { name: "risk_scoring", params: { approve_threshold: 45 } },
    ]
  );

  const defaultRules = [
    { kind: "any_failed",  config: { steps: ["dti_rule", "amount_policy"] },                   status: "REJECTED" },
    { kind: "flag_equals", config: { step: "sentiment_check", key: "flagged", equals: true }, status: "REJECTED" },
    { kind: "score_le",    config: { step: "risk_scoring", field: "risk", threshold: 45 },    status: "APPROVED" },
  ];

  const [rules, setRules] = useState(selected?.terminal_rules || defaultRules);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (selected?.id) {
      setName(selected.name);
      setSteps(selected.steps || []);
      setRules(selected.terminal_rules || defaultRules);
    } else {
      setName(`pipeline-${Date.now()}`);
      setRules(defaultRules);
    }
  }, [selected?.id]); // eslint-disable-line

  const setStepParam = (idx, key, raw) => {
    setSteps((prev) => {
      const next = [...prev];
      const cur = { ...next[idx] };
      const params = { ...(cur.params || {}) };

      if (key === "max_dti" || key === "approve_threshold") {
        const n = parseNumber(raw);
        if (!Number.isFinite(n)) setErrors((e) => ({ ...e, [key]: "Must be a number" }));
        else {
          setErrors((e) => { const { [key]: _, ...rest } = e; return rest; });
          params[key] = n;
        }
      } else if (key === "caps") {
        try {
          const val = typeof raw === "string" ? JSON.parse(raw) : raw;
          if (!val || typeof val !== "object") throw new Error();
          setErrors((e) => { const { caps: _d, ...rest } = e; return rest; });
          params[key] = val;
        } catch {
          setErrors((e) => ({ ...e, caps: "Invalid JSON" }));
        }
      } else {
        params[key] = raw;
      }

      cur.params = params;
      next[idx] = cur;
      return next;
    });
  };

  const addStep = () => setSteps((s) => [...s, { name: "dti_rule", params: { max_dti: 0.4 } }]);

  const save = async () => {
    setSaving(true);
    setErrors({});
    try {
      const payload = { name, steps, terminal_rules: rules };
      if (selected?.id) await PipelinesAPI.update(selected.id, payload);
      else await PipelinesAPI.create(payload);
      onSaved?.();
    } catch (e) {
      if (e?.status === 409) setErrors((er) => ({ ...er, name: e.message || "Name already exists" }));
      else alert(e?.message || "Failed to save pipeline");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={(e) => { e.preventDefault(); save(); }}>
      <div className="card">
        <div className="card-title">Pipeline Builder</div>

        {/* inset padding so headings don’t hug the border */}
        <section className="inset">
          <label className="label">
            <span className="field-title">Name</span>
            <input
              className="input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              aria-invalid={errors.name ? "true" : "false"}
            />
            {errors.name && <small className="error">{errors.name}</small>}
          </label>

          <details open className="details-block">
            <summary className="summary">Details</summary>

            <h3 className="steps-heading">Steps</h3>

            {steps.map((st, idx) => (
              <div key={idx} className="step-card">
                <label className="label">
                  <span className="field-title">Step kind</span>
                  <select
                    className="input"
                    value={st.name}
                    onChange={(e) => {
                      const name = e.target.value;
                      setSteps((prev) => {
                        const next = [...prev];
                        next[idx] = { name, params: {} };
                        return next;
                      });
                    }}
                  >
                    <option value="dti_rule">Debt-to-Income Rule</option>
                    <option value="amount_policy">Amount Policy</option>
                    <option value="sentiment_check">Sentiment Check</option>
                    <option value="risk_scoring">Risk Scoring</option>
                  </select>
                </label>

                {st.name === "dti_rule" && (
                  <label className="label">
                    <span className="field-title">max_dti</span>
                    <input
                      className="input"
                      inputMode="decimal"
                      placeholder="0.4"
                      defaultValue={st.params?.max_dti}
                      onBlur={(e) => setStepParam(idx, "max_dti", e.target.value)}
                    />
                    {errors.max_dti && <small className="error">{errors.max_dti}</small>}
                  </label>
                )}

                {st.name === "amount_policy" && (
                  <label className="label">
                    <span className="field-title">caps (JSON)</span>
                    <textarea
                      className="textarea"
                      defaultValue={JSON.stringify(
                        st.params?.caps ?? { ES: 30000, FR: 25000, DE: 35000, OTHER: 20000 },
                        null,
                        2
                      )}
                      onBlur={(e) => setStepParam(idx, "caps", e.target.value)}
                    />
                    {errors.caps && <small className="error">{errors.caps}</small>}
                  </label>
                )}

                {st.name === "risk_scoring" && (
                  <label className="label">
                    <span className="field-title">approve_threshold</span>
                    <input
                      className="input"
                      inputMode="numeric"
                      placeholder="45"
                      defaultValue={st.params?.approve_threshold}
                      onBlur={(e) => setStepParam(idx, "approve_threshold", e.target.value)}
                    />
                    {errors.approve_threshold && <small className="error">{errors.approve_threshold}</small>}
                  </label>
                )}

                <div className="row gap">
                  <button
                    type="button"
                    className="btn btn-danger"
                    onClick={() => setSteps((prev) => prev.filter((_, i) => i !== idx))}
                  >
                    Remove
                  </button>

                  <button
                    type="button"
                    className="btn btn-ghost btn-icon"
                    title="Move up"
                    onClick={() =>
                      setSteps((prev) => {
                        const next = [...prev];
                        if (idx > 0) [next[idx - 1], next[idx]] = [next[idx], next[idx - 1]];
                        return next;
                      })
                    }
                  >
                    ↑
                  </button>

                  <button
                    type="button"
                    className="btn btn-ghost btn-icon"
                    title="Move down"
                    onClick={() =>
                      setSteps((prev) => {
                        const next = [...prev];
                        if (idx < next.length - 1) [next[idx + 1], next[idx]] = [next[idx], next[idx + 1]];
                        return next;
                      })
                    }
                  >
                    ↓
                  </button>
                </div>
              </div>
            ))}

            <button type="button" className="btn btn-primary" onClick={addStep}>＋ Add Step</button>
          </details>
        </section>
      </div>

      {/* Terminal Rules editor */}
      <RuleEditor value={rules} onChange={setRules} />

      <div className="row gap mt">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {selected?.id ? "Update Pipeline" : "Create Pipeline"}
        </button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
