FROM node:20-alpine AS build

WORKDIR /app
# 构建上下文是仓库根目录，需要显式复制前端与共享帮助文档。
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
COPY content/help /content/help

ARG VITE_AGENT_URL
ENV VITE_AGENT_URL=${VITE_AGENT_URL}
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
