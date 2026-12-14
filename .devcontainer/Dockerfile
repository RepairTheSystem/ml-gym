FROM node:24-bookworm-slim AS tools
RUN npm install --prefix /opt/pnpm --no-audit --no-fund pnpm@11.25.0

FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm
COPY --from=tools /usr/local/bin/node /usr/local/bin/node
COPY --from=tools /opt/pnpm /opt/pnpm
RUN ln -s /opt/pnpm/node_modules/.bin/pnpm /usr/local/bin/pnpm \
    && node --version && pnpm --version && command -v flock && command -v curl
