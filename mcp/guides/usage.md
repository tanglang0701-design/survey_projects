# SurveyStar 操作手册

本手册面向使用 MCP 的 AI 助手。只连接 MCP、没有安装本地 Skill 时，也应按本手册操作。

## 1. 平台能做什么

- **普通问卷**：4 种题型（单选、多选、填空、评分），可发布、统计、查看文本答案、导出。
- **网页**：保存一段完整 HTML，沙箱展示，不产生答卷。
- **AI 报告**：基于统计、交叉分析和抽样文本生成分析报告，可发布成网页分享。

## 2. 工具清单

### 通用

| 工具 | 用途 |
|---|---|
| `get_me` | 验证 Token，查看当前用户 |
| `list_surveys` | 列出我的问卷/网页，支持关键词、类型、状态筛选 |
| `get_survey` | 查看元信息；网页不返回 HTML 正文 |
| `publish_survey` | 发布 |
| `close_survey` | 关闭 |
| `get_usage_guide` | 本手册 |
| `get_webpage_guide` | 网页生成规范 |
| `get_report_guide` | AI 报告规范 |
| `get_ai_points` | 查看 AI 点数余额（只读） |

### 普通问卷

| 工具 | 用途 |
|---|---|
| `create_survey` | 创建草稿并写入题目 |
| `update_survey` | 修改草稿；已发布只能改基础信息 |
| `get_stats` | 各题汇总统计 |
| `cross_tabulate` | 两道选择题交叉分析 |
| `list_text_answers` | 填空题答案分页 |
| `list_responses` | 原始答卷分页 |
| `export_responses` | 生成 5 分钟下载链接 |

### 网页

| 工具 | 用途 |
|---|---|
| `create_webpage` | 创建网页草稿 |
| `update_webpage` | 修改 HTML；发布后仍可改 |
| `get_webpage_html` | 读取 HTML 正文 |

## 3. 普通问卷标准流程

### 新建并发布

1. 向用户确认：目的、题型、题目、选项、是否必答、截止时间。
2. 调用 `create_survey`，传入 `title` 和 `questions`。
3. 把题目清单复述给用户确认。
4. 用户确认后调用 `publish_survey`。
5. 返回 `public_url` 给用户。

题目格式：

```json
{
  "type": "single_choice",
  "title": "你所在的部门",
  "required": true,
  "options": ["研发", "产品", "运营", "其他"]
}
```

可选设置：

- `multiple_choice`：`min_selected`、`max_selected`
- `text`：`multiline`、`max_length`、`placeholder`
- `rating`：`max`、`min_label`、`max_label`

也支持 JSONL：每行一个题目对象，空行和以 `#` 开头的注释行会被忽略。

```jsonl
{"type": "single_choice", "title": "你所在的部门", "required": true, "options": ["研发", "产品", "运营", "其他"]}
{"type": "rating", "title": "整体满意度", "required": true, "max": 5}
{"type": "text", "title": "还有什么建议？", "multiline": true, "max_length": 500}
```

调用 `create_survey` 或 `update_survey` 时，把 JSONL 文本传给 `questions_jsonl` 参数；
`questions`（JSON 数组）和 `questions_jsonl` 二选一，不要同时提供。

### 查看结果

1. `get_survey` 看总量和状态。
2. `get_stats` 看各题汇总。
3. 需要分组差异时调用 `cross_tabulate`。
4. 需要开放题原文时调用 `list_text_answers`。
5. 需要下载全量数据时调用 `export_responses`，把链接给用户。

### 修改

- 草稿：可以改标题、说明、题目、截止时间。
- 已发布：只能改标题、说明、截止时间；题目结构锁定。
- 关闭后可以重新发布吗？当前平台不支持重新发布，需要新建。

## 4. 网页标准流程

1. 向用户确认用途、风格、内容、是否需要图表。
2. 调用 `get_webpage_guide`，按规范生成单个 HTML 文件。
3. 把 HTML 的关键内容和效果说明给用户确认。
4. 调用 `create_webpage` 创建草稿。
5. 用户确认后调用 `publish_survey`，返回公开链接。
6. 修改时先 `get_webpage_html`，再做局部修改，调用 `update_webpage`。

网页注意事项：

- 只做展示/跳转，不包含提交到平台的数据表单。
- 需要收集数据时，改用普通问卷。
- 沙箱内不能使用 Cookie、localStorage、父页面访问。

## 5. AI 报告标准流程

1. 确认：哪份问卷、时间范围、关注题目、报告用途。
2. 调用 `get_report_guide`。
3. 取数：
   - `get_survey` 看总量；
   - `get_stats` 拿汇总；
   - `cross_tabulate` 或 `get_report_data(cross_tabs=...)` 做交叉；
   - `get_report_data` 拿抽样文本。
4. 生成 Markdown 报告，按 7 节结构。
5. 让用户确认内容和是否公开。
6. 需要分享时用 `create_webpage` 发布，否则保存为本地文件。

## 6. 通用约束

- **不提供删除工具**。用户要删除时，引导到网页端；网页端只允许删草稿。
- 发布、关闭前必须让用户确认。
- 只操作当前用户自己的内容。
- 原始答卷和文本可能包含个人信息，不要外传，不要写进公开报告。
- 401 表示 Token 无效或过期，让用户到平台“API Token”页面重新生成。
- 404 表示内容不存在或不属于当前用户，不要猜测。

## 7. 常见任务示例

### 满意度问卷

用户：“帮我做一份员工满意度问卷，匿名，10 题左右。”

1. 生成题目：部门、整体满意度（评分 1–5）、工作环境、沟通、成长、建议（填空）等。
2. 让用户确认。
3. `create_survey` → `publish_survey` → 返回链接。

### 交叉分析

用户：“看看男女对服务员的偏好有没有差异。”

1. `get_survey` 找到“性别”和“最喜欢的服务员”的题目 ID。
2. `cross_tabulate`。
3. 解读 `row_percent` 和 `col_percent`，说明多选口径。

### 报告

用户：“给这份问卷生成一份分析报告。”

1. `get_report_guide`。
2. `get_report_data`，对关键题加 `cross_tabs`。
3. 按 7 节结构生成报告。
4. 用户确认后发布成网页。
