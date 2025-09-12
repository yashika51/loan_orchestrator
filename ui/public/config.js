// ui/public/config.js
// Build-time default; will be overridden at runtime by entrypoint.sh in the Nginx image.
(function () {
  const fromVite = (typeof import.meta !== "undefined" && import.meta.env && import.meta.env.VITE_API_BASE) || undefined;
  window.__API_BASE__ = window.__API_BASE__ || fromVite || "http://localhost:8000";
})();
