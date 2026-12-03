# Development image: Vite dev server. Source is bind-mounted by docker compose.
FROM node:20-alpine
WORKDIR /app
RUN corepack enable
COPY package.json pnpm-lock.yaml* ./
RUN pnpm install
COPY . .
RUN chmod +x /app/docker-entrypoint.sh
EXPOSE 5174
ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["pnpm", "dev", "--host", "0.0.0.0", "--port", "5174"]
