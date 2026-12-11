# Two images from one file:
#
#   web  — production: the built app served by Caddy, which also proxies the
#          API. Used by docker-compose.prod.yml (`target: web`).
#   dev  — development: the Vite dev server with hot reload. The last stage,
#          so a plain `docker compose up` keeps building it.

FROM node:24-alpine AS deps
WORKDIR /app
# Install from the lockfile so container and host resolve identical versions.
COPY package.json package-lock.json ./
RUN npm ci

FROM deps AS build
COPY . .
RUN npm run build

FROM caddy:2-alpine AS web
COPY --from=build /app/dist /srv
# The Caddyfile is mounted by docker-compose.prod.yml from deploy/Caddyfile,
# so the site address and headers can change without a rebuild.

FROM deps AS dev
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev"]
