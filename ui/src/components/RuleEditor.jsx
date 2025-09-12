import React, { useState } from "react";

const ALLOWED_STATUSES = ["APPROVED", "REJECTED", "NEEDS_REVIEW"];
const RULE_KINDS = [
  { value: "any_failed", label: "Any Failed" },
  { value: "flag_equals", label: "Flag Equals" },
  { value: "score_le", label: "Score ≤ (threshold)" },
  { value: "greater_than", label: "Score > (threshold)" },
];

function RuleRow({ rule, onChange, onRemove, onUp, onDown, index, total }) {
  const kind = rule.kind || "any_failed";
  const cfg = rule.config || {};
  const status = String(rule.status || "NEEDS_REVIEW");

  const update = (patch) => onChange({ ...rule, ...patch });
  const updateCfg = (patch) => onChange({ ...rule, config: { ...(rule.config || {}), ...patch } });

  return (
    <div className="rule-row">
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: 8, alignItems: "center" }}>
        <select className="input" value={kind} onChange={(e) => update({ kind: e.target.value, config: {} })}>
          {RULE_KINDS.map((k) => (
            <option key={k.value} value={k.value} title={k.label}>{k.label}</option>
          ))}
        </select>

        <select className="input" value={status} onChange={(e) => update({ status: e.target.value })}>
          {ALLOWED_STATUSES.map((s) => (
            <option key={s} value={s} title={s}>{s}</option>
          ))}
        </select>

        <div className="rule-row__actions">
          <button type="button" className="btn btn-ghost btn-icon" onClick={onUp} disabled={index === 0} title="Move up">↑</button>
          <button type="button" className="btn btn-ghost btn-icon" onClick={onDown} disabled={index === total - 1} title="Move down">↓</button>
          <button type="button" className="btn btn-danger btn-icon" onClick={onRemove} title="Remove">✕</button>
        </div>
      </div>

      {/* Config editor */}
      {kind === "any_failed" && (
        <div style={{ marginTop: 6 }}>
          <div className="steps-title">Steps (comma-separated)</div>
          <input
            className="input"
            placeholder="dti_rule, amount_policy"
            defaultValue={(cfg.steps || []).join(", ")}
            onBlur={(e) =>
              updateCfg({
                steps: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
              })
            }
          />
        </div>
      )}

      {kind === "flag_equals" && (
        <div className="grid grid-3" style={{ marginTop: 8 }}>
          <label className="label">
            <span className="field-title">Step</span>
            <input className="input" placeholder="sentiment_check" defaultValue={cfg.step || ""} onBlur={(e) => updateCfg({ step: e.target.value })} />
          </label>
          <label className="label">
            <span className="field-title">Key</span>
            <input className="input" placeholder="flagged" defaultValue={cfg.key || ""} onBlur={(e) => updateCfg({ key: e.target.value })} />
          </label>
          <label className="label">
            <span className="field-title">Equals</span>
            <input
              className="input"
              placeholder="true | false | text"
              defaultValue={String(cfg.equals ?? "")}
              onBlur={(e) => {
                const v = e.target.value.trim();
                let parsed = v;
                if (v === "true") parsed = true;
                else if (v === "false") parsed = false;
                updateCfg({ equals: parsed });
              }}
            />
          </label>
        </div>
      )}

      {(kind === "score_le" || kind === "greater_than") && (
        <div className="grid grid-3" style={{ marginTop: 8 }}>
          <label className="label">
            <span className="field-title">Step</span>
            <input className="input" placeholder="risk_scoring" defaultValue={cfg.step || ""} onBlur={(e) => updateCfg({ step: e.target.value })} />
          </label>
          <label className="label">
            <span className="field-title">Field</span>
            <input className="input" placeholder="risk" defaultValue={cfg.field || ""} onBlur={(e) => updateCfg({ field: e.target.value })} />
          </label>
          <label className="label">
            <span className="field-title">Threshold</span>
            <input
              className="input"
              inputMode="decimal"
              placeholder="45"
              defaultValue={cfg.threshold ?? ""}
              onBlur={(e) => {
                const n = Number(String(e.target.value).replace(",", "."));
                updateCfg({ threshold: Number.isFinite(n) ? n : e.target.value });
              }}
            />
          </label>
        </div>
      )}
    </div>
  );
}

export default function RuleEditor({ value, onChange }) {
  const [rules, setRules] = useState(value || []);
  const [newRule, setNewRule] = useState({
    kind: "any_failed",
    config: { steps: ["dti_rule", "amount_policy"] },
    status: "REJECTED",
  });

  const [rawOpen, setRawOpen] = useState(false);
  const [raw, setRaw] = useState(() => JSON.stringify(rules, null, 2));
  const [rawError, setRawError] = useState("");

  const commit = (next) => {
    setRules(next);
    onChange?.(next);
    setRaw(JSON.stringify(next, null, 2));
    setRawError("");
  };

  const add = () => commit([...rules, newRule]);
  const updateAt = (i, r) => commit(rules.map((x, idx) => (idx === i ? r : x)));
  const removeAt = (i) => commit(rules.filter((_, idx) => idx !== i));
  const moveUp = (i) => i > 0 && commit(rules.map((x, idx, arr) => (idx === i - 1 ? arr[i] : idx === i ? arr[i - 1] : x)));
  const moveDown = (i) => i < rules.length - 1 && commit(rules.map((x, idx, arr) => (idx === i + 1 ? arr[i] : idx === i ? arr[i + 1] : x)));

  const applyRaw = () => {
    try {
      const parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) throw new Error("JSON must be an array of rules.");
      parsed.forEach((r, i) => {
        if (!r.kind) throw new Error(`Rule ${i + 1} missing "kind"`);
        if (!r.status) throw new Error(`Rule ${i + 1} missing "status"`);
      });
      commit(parsed);
      setRawError("");
    } catch (e) {
      setRawError(e.message || "Invalid JSON");
    }
  };

  return (
    <div className="card">
      <div className="card-title">Terminal Rules</div>

      {/* inset padding so headings & labels don’t hug the border */}
      <section className="inset">
        <p className="muted" style={{ marginTop: 0 }}>
          Ordered rules decide the final status. If none match, the engine falls back to <b>NEEDS_REVIEW</b>.
        </p>

        {rules.length === 0 && <div className="badge">No rules yet.</div>}

        {rules.map((rule, i) => (
          <RuleRow
            key={i}
            rule={rule}
            index={i}
            total={rules.length}
            onChange={(r) => updateAt(i, r)}
            onRemove={() => removeAt(i)}
            onUp={() => moveUp(i)}
            onDown={() => moveDown(i)}
          />
        ))}

        <div className="form-section">
          <div className="section-title">Add Rule (Quick)</div>

          {/* align items from the top so the inputs don’t hang down */}
          <div className="grid grid-4 align-start">
            <label className="label">
              <span className="field-title">Kind</span>
              <select
                className="input"
                value={newRule.kind}
                onChange={(e) => {
                  const kind = e.target.value;
                  let cfg = {};
                  if (kind === "any_failed") cfg = { steps: ["dti_rule", "amount_policy"] };
                  if (kind === "flag_equals") cfg = { step: "sentiment_check", key: "flagged", equals: true };
                  if (kind === "score_le") cfg = { step: "risk_scoring", field: "risk", threshold: 45 };
                  if (kind === "greater_than") cfg = { step: "risk_scoring", field: "risk", threshold: 60 };
                  setNewRule((r) => ({ ...r, kind, config: cfg }));
                }}
              >
                {RULE_KINDS.map((k) => (
                  <option key={k.value} value={k.value} title={k.label}>{k.label}</option>
                ))}
              </select>
            </label>

            <label className="label">
              <span className="field-title">Status</span>
              <select className="input" value={newRule.status} onChange={(e) => setNewRule((r) => ({ ...r, status: e.target.value }))}>
                {ALLOWED_STATUSES.map((s) => (
                  <option key={s} value={s} title={s}>{s}</option>
                ))}
              </select>
            </label>

            <label className="label">
              <span className="field-title">Steps / Field</span>
              <input
                className="input"
                placeholder="risk_scoring  |  dti_rule, amount_policy"
                onBlur={(e) => {
                  if (newRule.kind === "any_failed") {
                    const steps = e.target.value.split(",").map((s) => s.trim()).filter(Boolean);
                    setNewRule((r) => ({ ...r, config: { steps: steps.length ? steps : ["dti_rule", "amount_policy"] } }));
                  } else {
                    setNewRule((r) => ({ ...r, config: { ...(r.config || {}), step: e.target.value || "risk_scoring" } }));
                  }
                }}
              />
            </label>

            <label className="label">
              <span className="field-title">Threshold / Equals</span>
              <input
                className="input"
                placeholder="risk | 45 | true"
                onBlur={(e) => {
                  const v = e.target.value.trim();
                  setNewRule((r) => {
                    if (r.kind === "score_le" || r.kind === "greater_than") {
                      const n = Number(String(v).replace(",", "."));
                      return { ...r, config: { ...(r.config || {}), field: "risk", threshold: Number.isFinite(n) ? n : 45 } };
                    }
                    if (r.kind === "flag_equals") {
                      let eq = v;
                      if (v === "true") eq = true;
                      if (v === "false") eq = false;
                      return { ...r, config: { ...(r.config || {}), key: "flagged", equals: eq } };
                    }
                    return r;
                  });
                }}
              />
            </label>
          </div>

          <div style={{ marginTop: 8 }}>
            <button type="button" className="btn btn-primary" onClick={add}>Add Rule</button>
          </div>
        </div>

        {/* RAW JSON (editable) */}
        <div className="form-section">
          <div className="json-title">
            <span>Raw JSON</span>
            <button type="button" className="btn btn-ghost" onClick={() => setRawOpen((v) => !v)}>
              {rawOpen ? "Hide" : "Show"}
            </button>
          </div>

          {rawOpen && (
            <>
              <textarea
                className="textarea json-editor"
                value={raw}
                onChange={(e) => setRaw(e.target.value)}
                spellCheck={false}
                style={{ fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace" }}
              />
              <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 6 }}>
                <button type="button" className="btn btn-primary" onClick={applyRaw}>Apply JSON</button>
                {rawError && <span className="badge danger">{rawError}</span>}
              </div>
            </>
          )}
        </div>
      </section>
    </div>
  );
}
