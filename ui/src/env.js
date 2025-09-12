export function resolveApiBase() {
  const fromWindow = (typeof window !== "undefined" && window.__API_BASE__) || undefined;
  const fromVite = (typeof import.meta !== "undefined" && import.meta.env && import.meta.env.VITE_API_BASE) || undefined;
  return fromWindow || fromVite || "http://localhost:8000";
}
