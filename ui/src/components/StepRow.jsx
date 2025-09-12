import React, { useEffect, useMemo, useState } from "react";
import ParamEditor from "./ParamEditor";

export default function StepRow({ step, catalog, onChange, onRemove, onMoveUp, onMoveDown }) {
  const spec = catalog.find((s) => s.name === step.name) || catalog[0];
  const [local, setLocal] = useState(step);
  useEffect(() => setLocal(step), [step]);

  const paramKeys = useMemo(
    () => Object.keys(spec.paramsDefaults || {}),
    [spec]
  );

  const updateParam = (key, value) => {
    const next = { ...local, params: { ...local.params, [key]: value } };
    setLocal(next);
    onChange(next);
  };

  return (
    <div className="card" style={{ padding: 12, marginBottom: 8 }}>
      <div className="row" style={{ gap: 8, marginBottom: 8 }}>
        <select
          className="input"
          value={local.name}
          onChange={(e) => {
            const chosen = e.target.value;
            const chosenSpec = catalog.find((s) => s.name === chosen);
            const next = {
              name: chosen,
              params: structuredClone(chosenSpec?.paramsDefaults || {}),
            };
            setLocal(next);
            onChange(next);
          }}
          style={{ maxWidth: 260 }}
        >
          {catalog.map((s) => (
            <option key={s.name} value={s.name}>
              {s.label || s.name}
            </option>
          ))}
        </select>

        <div className="toolbar">
          <button type="button" className="btn btn-icon" onClick={onMoveUp}>↑</button>
          <button type="button" className="btn btn-icon" onClick={onMoveDown}>↓</button>
          <button type="button" className="btn btn-danger btn-sm" onClick={onRemove}>
            Remove
          </button>
        </div>
      </div>

      {spec.help && (
        <p style={{ fontSize: 12, color: "#6b7280", margin: "4px 0 8px" }}>
          {spec.help}
        </p>
      )}

      {paramKeys.length === 0 ? (
        <div style={{ fontSize: 12, color: "#6b7280" }}>No parameters</div>
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          {paramKeys.map((k) => (
            <ParamEditor
              key={k}
              label={k}
              value={local.params?.[k]}
              onChange={(v) => updateParam(k, v)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
