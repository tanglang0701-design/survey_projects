# SurveyStar 前端

## 本地运行

先启动后端（默认 <http://127.0.0.1:8100>），然后：

```bash
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>。

- Vite 已把 `/api` 代理到 `http://127.0.0.1:8100`，不需要处理 CORS。
- 构建：`npm run build`，输出在 `dist/`。
- 类型检查（可选）：`npm run typecheck`。
- 单元测试：`npm run test`。
- 浏览器烟测（需后端 8100、前端 5173 已启动）：`npm run browser-check`。

## 主要页面

- `/login`、`/register`
- `/surveys`、`/surveys/new`
- `/surveys/:id/edit`（普通问卷）
- `/surveys/:id/webpage`（网页）
- `/surveys/:id/stats`
- `/s/:slug`（公开答题/网页）
