---
title: MCP 使用说明
slug: mcp
order: 13
audience: creator
summary: 在 Claude Code 等支持 MCP 的 AI 工具中，用 API Token 直接操作 SurveyStar。
keywords: MCP, API Token, Claude Code, 工具, 集成, 自动化
updated: 2026-12-06
related_routes: /tokens
doc_type: help
product_area: mcp
---

# MCP 使用说明

MCP（Model Context Protocol）是一种让 AI 工具调用外部能力的协议。SurveyStar 提供 MCP 服务，配置完成后，你可以在 Claude Code 等支持 MCP 的客户端里直接创建问卷、发布网页、查看统计和导出答卷。

MCP 与平台内「AI 助手」是两套入口：

- **平台内 AI 助手**：在 SurveyStar 页面里对话，使用主站登录态，无需配置。
- **MCP**：在你自己的 AI 工具里调用，需要创建 API Token 并配置 MCP 地址。

## 前置条件

1. 已有 SurveyStar 账号，并能正常登录主站。
2. 使用的客户端支持 MCP。本期主要适配 Claude Code。
3. 能访问 MCP 服务地址（本地开发为 `http://127.0.0.1:8200/mcp`，生产环境由管理员提供域名）。

## 第一步：创建 API Token

1. 登录主站，点击顶部导航「API Token」。
2. 点击「创建 Token」，填写用途名称，例如“Claude Code”。
3. 创建成功后立即复制 Token。**Token 只在创建时显示一次**，关闭页面后无法再次查看。
4. 不再使用时，回到同一页面停用或删除 Token。

![API Token 页面](/help/images/mcp-01-token.png)

*图：API Token 页面。创建后立即复制 Token，并妥善保存。*

Token 代表你的账号权限，请勿写入代码仓库、聊天记录或公开文档。怀疑泄露时，立即停用并重新创建。

## 第二步：配置 Claude Code

在终端执行：

```bash
claude mcp add --transport http surveystar https://<你的服务域名>/mcp \
  --header "Authorization: Bearer svt_xxx"
```

把 `https://<你的服务域名>/mcp` 换成管理员提供的 MCP 地址，把 `svt_xxx` 换成上一步复制的 Token。

本地开发时可以连接本机服务：

```bash
claude mcp add --transport http surveystar http://127.0.0.1:8200/mcp \
  --header "Authorization: Bearer svt_xxx"
```

## 第三步：验证连接

```bash
claude mcp list
```

列表中应出现 `surveystar`，状态为已连接。然后在对话里说：

> 用 SurveyStar 列一下我的问卷。

如果助手调用了 `list_surveys` 并返回问卷列表，说明配置成功。

常见连接失败原因：

| 现象 | 可能原因 | 处理 |
|---|---|---|
| 401 / 403 | Token 错误、过期或已停用 | 重新创建 Token 并更新配置 |
| 404 | MCP 路径不正确 | 确认地址以 `/mcp` 结尾 |
| 421 | Host 不在服务端白名单 | 联系管理员把域名加入 `MCP_ALLOWED_HOSTS` |
| 连接超时 | 网络或服务不可达 | 检查网络、端口和反向代理 |

## 可以做什么

MCP 暴露的能力与平台基本一致，共 20 个工具（含可选的 `get_ai_points`）：

| 分类 | 工具 |
|---|---|
| 通用 | `get_me`、`list_surveys`、`get_survey`、`publish_survey`、`close_survey`、`get_usage_guide`、`get_webpage_guide`、`get_report_guide`、`get_ai_points` |
| 普通问卷 | `create_survey`、`update_survey`、`get_stats`、`cross_tabulate`、`list_text_answers`、`list_responses`、`export_responses` |
| 网页 | `create_webpage`、`update_webpage`、`get_webpage_html` |
| 报告 | `get_report_data` |

MCP **不提供删除工具**。需要删除时请回到主站列表页操作。

## 典型用法

### 创建问卷

1. 告诉 AI 工具问卷目的、对象和题目方向。
2. 工具会先调用 `get_usage_guide`，再给出题目草稿。
3. 你确认标题和题目后，工具调用 `create_survey`。
4. 再次确认后调用 `publish_survey`，返回公开链接。

发布后普通问卷的题目结构不可修改；发布前务必确认题目。

### 查看统计和导出

- `get_survey`：查看问卷状态和答卷数量。
- `get_stats`：查看各题汇总。
- `cross_tabulate`：按两个题目做交叉分析。
- `list_text_answers`：抽样查看开放题原文。
- `export_responses`：生成 CSV 或 XLSX 下载链接，有效期 5 分钟。

### 制作网页

1. 先调用 `get_webpage_guide` 获取生成规范。
2. 生成单个完整 HTML 文件，通过 `create_webpage` 创建草稿。
3. 预览确认后调用 `publish_survey` 发布。
4. 后续修改先 `get_webpage_html`，再 `update_webpage`。

### 生成分析报告

1. 调用 `get_report_guide` 了解报告结构。
2. 优先用 `get_report_data` 一次获取统计、交叉分析和抽样文本，避免逐页拉取全部答卷。
3. 报告必须写明样本量、时间范围、抽样方式和局限性。
4. 发布为网页前，确认没有敏感文本。

## 权限与安全

- MCP 只透传你的 API Token，所有权限校验、提交校验和统计口径仍由后端执行。
- 每个 Token 只能访问其所属账号的内容，无法读取其他用户的数据。
- 导出链接短期有效，请勿转发给无关人员。
- MCP 服务不需要也不会接触数据库密码或登录密钥；这些配置只保留在后端。
- 对外发布问卷、网页或报告前，请人工检查内容是否包含个人信息或敏感数据。

## 与平台内 AI 助手的区别

| 对比项 | 平台内 AI 助手 | MCP |
|---|---|---|
| 使用位置 | SurveyStar 助手页面 | Claude Code 等外部 AI 工具 |
| 登录方式 | 主站单点登录 | API Token |
| 需要配置 | 不需要 | 需要配置 MCP 地址和 Token |
| 适合场景 | 日常创建和管理内容 | 在开发工具中批量处理、自动化 |

如果你只是想用对话完成问卷或报告，优先使用 [AI 助手](/help/agent)，配置更简单。

## 常见问题

### Token 创建后还能再查看吗？

不能。Token 只在创建时显示一次。如果丢失，请停用旧 Token 并重新创建。

### 一个账号可以创建多个 Token 吗？

可以。建议按用途分别创建，例如“Claude Code”“本地调试”，便于单独停用。

### 为什么工具返回 404 或 403？

先确认内容属于当前 Token 对应的账号。MCP 只操作当前账号自己的内容，访问他人内容会返回不存在或无权限。

### MCP 能删除问卷吗？

不能。MCP 不提供删除工具。请回到主站列表页删除草稿，或使用「清空所有」清理全部内容；清空不可恢复。
