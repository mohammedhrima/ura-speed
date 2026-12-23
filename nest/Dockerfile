FROM node:22-bookworm-slim
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 make g++ \
    && rm -rf /var/lib/apt/lists/*
COPY package.json tsconfig.json ./
RUN npm install --legacy-peer-deps
COPY src ./src
RUN npm run build
EXPOSE 8080
CMD ["node", "dist/main.js"]
