# ---- Build stage ----
FROM node:20-alpine AS build
WORKDIR /app

# install deps (no lockfile needed)
COPY package.json ./
RUN npm install --no-audit --no-fund

# copy source
COPY . .

# set build-time API base (for Vite; runtime can still override via window.__API_BASE__)
ARG API_BASE=http://localhost:8000
ENV VITE_API_BASE=$API_BASE

# build
RUN npm run build

# ---- Runtime stage ----
FROM nginx:alpine
WORKDIR /usr/share/nginx/html

# copy build artifacts
COPY --from=build /app/dist ./

# entrypoint sets window.__API_BASE__ for runtime (overrides VITE build if provided)
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# nginx config for SPA
COPY nginx.conf /etc/nginx/conf.d/default.conf

# default API_BASE can be overridden at `docker compose up` time
ENV API_BASE=http://localhost:8000

EXPOSE 80
ENTRYPOINT ["/entrypoint.sh"]
CMD ["nginx", "-g", "daemon off;"]
