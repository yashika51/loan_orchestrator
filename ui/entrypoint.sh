#!/bin/sh
set -e

# Generate runtime config.js for API base
cat > /usr/share/nginx/html/config.js <<EOF
window.__API_BASE__ = "${API_BASE}";
EOF

exec "$@"
