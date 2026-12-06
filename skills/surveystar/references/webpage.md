# 网页生成规范

AI 生成的网页会保存为 `webpage` 类型内容，在沙箱 iframe 中展示。生成前必须阅读本规范。

## 1. 产出形态

- 必须是**单个完整 HTML 文件**：包含 `<!DOCTYPE html>`、`<html>`、`<head>`、`<body>`。
- 必须可直接在浏览器运行，不依赖 npm、Vite、Webpack 等构建工具。
- 不引用本地文件；图片、样式、脚本使用外链或内联。
- 必须包含移动端 viewport：

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
```

- 服务端会注入 `<base target="_blank">`，相对链接不生效，链接和资源都使用完整 URL。
- HTML 总大小不超过 1MB，建议不超过 300KB。

## 2. 外部资源：阿里云 CDN + 固定版本

JS/CSS 优先使用阿里云 CDN `https://g.alicdn.com/...`，**必须写死具体版本号**。

### 正确示例

```html
<!-- ECharts 5.6.0 -->
<script src="https://g.alicdn.com/code/lib/echarts/5.6.0/echarts.min.js"></script>
```

### 错误示例

```html
<!-- 禁止：没有版本号 -->
<script src="https://g.alicdn.com/code/lib/echarts/echarts.min.js"></script>

<!-- 禁止：http -->
<script src="http://g.alicdn.com/code/lib/echarts/5.6.0/echarts.min.js"></script>

<!-- 禁止：未知 CDN -->
<script src="https://unknown-cdn.example.com/echarts.min.js"></script>
```

### 规则

| 项 | 要求 |
|---|---|
| CDN 域名 | 优先 `https://g.alicdn.com`；其他 CDN 需用户确认 |
| 版本 | 固定到具体版本，禁止 `latest`、`@latest` |
| 协议 | 必须 HTTPS |
| 路径格式 | 参考 `https://g.alicdn.com/code/lib/<库名>/<版本>/<文件>` |
| 常见库 | ECharts、Lodash、Day.js 等 |
| 不确定版本时 | 不要猜，先询问用户或改用原生实现 |
| 内联 | 只内联小段 CSS/JS；组件库、图表库一律外链 |

外链资源不计入 HTML 1MB 限制，但会影响加载时间。

## 3. 沙箱限制

网页运行在 `CSP: sandbox` 且 iframe **没有 `allow-same-origin`** 的环境中，以下能力不可用：

| 禁止 | 说明 |
|---|---|
| `document.cookie` | Cookie 不可用 |
| `localStorage` / `sessionStorage` / `IndexedDB` | 存储不可用 |
| `window.parent` / `window.top` 的 DOM | 跨源，会被拒绝 |
| 需要登录态的 SDK | 沙箱内没有平台会话 |
| 表单提交到平台后端 | 网页类型没有答卷存储 |
| 依赖同源的接口请求 | 没有同源上下文 |

允许：展开/收起、轮播、Tab、动画、图表、跳转外部完整 URL。

**需要收集数据时，改用普通问卷，不要用网页。**

## 4. 内容与可用性

- 标题、说明与页面内容一致，不夸大、不误导。
- 使用语义化标签：`header`、`main`、`section`、`footer`。
- 图片必须有 `alt`，正文对比度足够。
- 响应式布局，手机和桌面都能正常显示。
- 发布前让用户预览或确认效果。

## 5. 禁止事项

- 自动播放音频/视频。
- 自动弹窗、强制跳转、遮挡层。
- 混淆脚本、挖矿脚本、外链不明站点。
- 伪造平台界面或登录框。
- 收集用户输入并发送到第三方。
- `http://` 资源、`@latest` 版本、未知 CDN。

## 6. ECharts 图表示例

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>满意度分布</title>
  <style>
    body { margin: 0; font-family: system-ui, sans-serif; background: #f7f8fa; }
    .wrap { max-width: 720px; margin: 0 auto; padding: 24px; }
    #chart { width: 100%; height: 360px; background: #fff; border-radius: 12px; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>满意度分布</h1>
    <div id="chart"></div>
  </div>

  <script src="https://g.alicdn.com/code/lib/echarts/5.6.0/echarts.min.js"></script>
  <script>
    const chart = echarts.init(document.getElementById('chart'));
    chart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: ['1 分', '2 分', '3 分', '4 分', '5 分'] },
      yAxis: { type: 'value' },
      series: [{ type: 'bar', data: [2, 5, 12, 40, 60], itemStyle: { color: '#1677ff' } }]
    });
    window.addEventListener('resize', () => chart.resize());
  </script>
</body>
</html>
```

图表要点：

- 容器必须有明确高度，否则 ECharts 不渲染。
- 脚本放在 `</body>` 前，或使用 `DOMContentLoaded`。
- 数据直接内联到 `setOption`，不要请求未知接口。

## 7. 发布前检查清单

- [ ] 单个完整 HTML，可直接打开
- [ ] 有 viewport meta
- [ ] 外链都是 HTTPS、`g.alicdn.com`、带具体版本
- [ ] 没有 `localStorage`、`cookie`、`window.parent`
- [ ] 没有提交到平台的表单
- [ ] HTML ≤1MB
- [ ] 手机宽度下显示正常
- [ ] 用户已经预览或确认
