# Next.js 15 app + Payload CMS 3 (standalone output). Build context: the repo root (pnpm workspace).
FROM node:22.21-alpine AS deps
RUN npm i -g pnpm@12.3.4 && apk add --no-cache libc6-compat
WORKDIR /repo
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY web/package.json web/
COPY tests/e2e/package.json tests/e2e/
RUN pnpm install --frozen-lockfile --filter payroll-suite-web

FROM deps AS build
COPY web web
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm --filter payroll-suite-web build

FROM node:22.21-alpine
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build --chown=node /repo/web/.next/standalone ./
COPY --from=build --chown=node /repo/web/.next/static ./web/.next/static
USER node
EXPOSE 3000
HEALTHCHECK CMD wget -qO- http://127.0.0.1:3000/api/pages?limit=1 >/dev/null || exit 1
CMD ["node", "web/server.js"]
