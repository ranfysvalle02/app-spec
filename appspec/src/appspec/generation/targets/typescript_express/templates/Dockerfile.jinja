FROM node:22-slim

WORKDIR /app

COPY package.json .
RUN npm install

# Copy the whole project context (tsconfig, *.ts, and static/ if present).
COPY . .

RUN npm run build

# Ensure the static directory exists even when the UI was not composed in.
RUN mkdir -p static

EXPOSE 8000

CMD ["node", "dist/server.js"]
