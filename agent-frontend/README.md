# Survey Agent Web

平台内 Agent 前端：React 19 + Vite + TypeScript。

## 本地运行

```bash
cd agent-frontend
npm install
npm run dev -- --port 5174
```

开发代理 `/api` 到 `http://127.0.0.1:8202`。

## 构建

```bash
npm run build
```

产物在 `dist/`，由 nginx 子域托管。

## 环境变量

```bash
VITE_MAIN_SITE_URL=http://127.0.0.1:5173
```

## 入口

主站 `/agent-entry` 生成一次性授权码并跳转：

```text
http://127.0.0.1:5174/sso?code=...
```

SSO 成功后 JWT 存在当前标签页的 `sessionStorage`，关闭标签页即清除。
