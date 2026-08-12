FROM node:20-alpine 

# pnpm'i konteyner içine yükleyen satır:
RUN npm install -g pnpm

WORKDIR /app
COPY . .
RUN pnpm install

CMD ["pnpm", "run", "dev"]