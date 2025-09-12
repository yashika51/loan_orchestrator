import React from "react";

export default function ParamEditor({ label, value, onChange }) {
  const isPrimitive = (v) =>
    ["string", "number", "boolean"].includes(typeof v) || v == null;

  if (isPrimitive(value)) {
    const inputType = typeof value === "number" ? "number" : "text";
    return (
      <label className="label">
        {label}
        <input
          className="input"
          type={inputType}
          value={value ?? ""}
          onChange={(e) => {
            const val =
              inputType === "number" ? Number(e.target.value) : e.target.value;
            onChange(Number.isNaN(val) ? 0 : val);
          }}
        />
      </label>
    );
  }

  return (
    <label className="label">
      {label} (JSON)
      <textarea
        className="textarea"
        value={JSON.stringify(value, null, 2)}
        onChange={(e) => {
          try {
            onChange(JSON.parse(e.target.value));
          } catch {
            /* ignore */
          }
        }}
      />
    </label>
  );
}
