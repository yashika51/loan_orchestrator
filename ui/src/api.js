// Robust API wrapper: better error messages + compact helpers
const API_BASE =
  window.API_BASE ||
  (window.__CONFIG__ && window.__CONFIG__.API_BASE) ||
  (import.meta?.env?.VITE_API_BASE ?? "http://localhost:8000");

// turn a backend envelope into a single readable string
function stringifyPayload(payload) {
  if (!payload) return "";
  if (payload.error) {
    const { message, details } = payload.error;
    if (typeof message === "string") return message;

    if (message && typeof message === "object") {
      if (Array.isArray(message.errors)) return message.errors.join("; ");
      try { return JSON.stringify(message); } catch { /* noop */ }
    }

    if (Array.isArray(details)) {
      // Pydantic validation array
      const first = details[0];
      if (first?.msg) return first.msg;
    }
  }
  // Fallbacks
  if (payload.detail) {
    if (Array.isArray(payload.detail) && payload.detail[0]?.msg) {
      return payload.detail[0].msg;
    }
    if (typeof payload.detail === "string") return payload.detail;
  }
  try { return JSON.stringify(payload); } catch { return ""; }
}

export function errorText(err) {
  if (!err) return "Unknown error";
  if (typeof err === "string") return err;
  if (err.message && typeof err.message === "string" && err.message !== "HTTP Error") return err.message;

  const fromPayload = stringifyPayload(err.payload);
  return fromPayload || `HTTP ${err.status ?? ""}`.trim();
}

async function handle(res) {
  if (res.ok) return res.status === 204 ? null : res.json();
  let payload = null, msg = `HTTP ${res.status}`;
  try { payload = await res.json(); msg = stringifyPayload(payload) || msg; }
  catch {
    try { msg = await res.text() || msg; } catch {}
  }
  const err = new Error(msg); err.status = res.status; err.payload = payload; throw err;
}

function j(path, opts = {}) {
  const hasBody = !!opts.body;
  const headers = hasBody ? { "Content-Type": "application/json", ...(opts.headers||{}) } : (opts.headers||{});
  const init = { method: opts.method || "GET", headers, body: hasBody ? JSON.stringify(opts.body) : undefined };
  return fetch(`${API_BASE}${path}`, init).then(handle);
}

export const ApplicationsAPI = {
  list: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.limit) qs.set("limit", params.limit);
    if (params.offset) qs.set("offset", params.offset);
    const q = qs.toString();
    return j(`/applications${q ? `?${q}` : ""}`);
  },
};

export const PipelinesAPI = {
  list: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.limit) qs.set("limit", params.limit);
    if (params.offset) qs.set("offset", params.offset);
    const q = qs.toString();
    return j(`/pipelines${q ? `?${q}` : ""}`);
  },
  get: (id) => j(`/pipelines/${id}`),
  create: (payload) => j(`/pipelines`, { method: "POST", body: payload }),
  update: (id, payload) => j(`/pipelines/${id}`, { method: "PUT", body: payload }),
  delete: (id) => j(`/pipelines/${id}`, { method: "DELETE" }),
};

export const RunsAPI = {
  create: (payload) => j(`/runs`, { method: "POST", body: payload }),
  list: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.application_id) qs.set("application_id", params.application_id);
    if (params.pipeline_id) qs.set("pipeline_id", params.pipeline_id);
    if (params.limit) qs.set("limit", params.limit);
    if (params.offset) qs.set("offset", params.offset);
    const q = qs.toString();
    return j(`/runs${q ? `?${q}` : ""}`);
  },
  get: (id) => j(`/runs/${id}`),
};
