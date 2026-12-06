---
name: surveystar
description: 使用 SurveyStar 问卷平台创建、发布、统计和导出问卷，生成网页或 AI 报告。当用户需要做调查、收集反馈、生成问卷、制作落地页、活动页、介绍页，或分析问卷数据时使用。
---

# SurveyStar

通过 MCP 工具操作 SurveyStar 问卷平台。平台支持普通问卷、网页和 AI 报告。

## 何时使用

出现以下需求时使用本 Skill：

- 做问卷、调查、满意度、反馈、报名、投票；
- 创建活动页、落地页、产品介绍页；
- 查看问卷统计、交叉分析、导出答卷；
- 基于问卷数据生成分析报告。

## 可用工具

### 通用

`get_me`、`list_surveys`、`get_survey`、`publish_survey`、`close_survey`、`get_usage_guide`、`get_webpage_guide`、`get_report_guide`、`get_ai_points`

### 普通问卷

`create_survey`、`update_survey`、`get_stats`、`cross_tabulate`、`list_text_answers`、`list_responses`、`export_responses`

### 网页

`create_webpage`、`update_webpage`、`get_webpage_html`

**平台不提供删除工具。** 用户要删除时，引导到网页端；网页端只允许删除草稿。

## 普通问卷流程

1. 向用户确认：目的、题型、题目、选项、必答、截止时间。
2. 调用 `create_survey`：

```json
{
  "title": "员工满意度调查",
  "description": "匿名填写，约 3 分钟",
  "questions": [
    {
      "type": "single_choice",
      "title": "你所在的部门",
      "required": true,
      "options": ["研发", "产品", "运营", "其他"]
    },
    {
      "type": "rating",
      "title": "整体满意度",
      "required": true,
      "max": 5
    },
    {
      "type": "text",
      "title": "还有什么建议？",
      "multiline": true,
      "max_length": 500
    }
  ]
}
```

也支持 JSONL 格式，每行一个题目对象（空行和 `#` 注释会被忽略）：

```jsonl
{"type": "single_choice", "title": "你所在的部门", "required": true, "options": ["研发", "产品"]}
{"type": "rating", "title": "整体满意度", "max": 5}
{"type": "text", "title": "还有什么建议？", "multiline": true}
```

调用时把 JSONL 文本传给 `questions_jsonl`，和 `questions` 二选一。

3. 把题目复述给用户确认。
4. 用户确认后调用 `publish_survey`，返回 `public_url`。

查看结果：

1. `get_survey` 看总量和状态。
2. `get_stats` 看各题汇总。
3. 需要分组差异时 `cross_tabulate`。
4. 需要原文时 `list_text_answers`。
5. 需要全量数据时 `export_responses`，把 5 分钟链接给用户。

修改规则：

- 草稿可以改标题、说明、题目、截止时间；
- 已发布只能改标题、说明、截止时间，题目锁定；
- 关闭后不能重新发布。

## 网页流程

1. 确认用途、风格、内容、是否需要图表。
2. 调用 `get_webpage_guide`，按规范生成**单个完整 HTML**。
3. 把页面结构和效果说明给用户确认。
4. `create_webpage` 创建草稿。
5. 用户确认后 `publish_survey`，返回公开链接。
6. 修改时先 `get_webpage_html`，再 `update_webpage`。

关键规范：

- JS/CSS 优先 `https://g.alicdn.com/...`，**固定版本号**，禁止 `@latest` 和 `http://`；
- 沙箱没有 same-origin：禁止 `cookie`、`localStorage`、`window.parent`；
- 只做展示/跳转，不包含提交到平台的数据表单；收集数据用普通问卷；
- HTML ≤1MB，移动端优先，图表容器必须有高度。

详细规范见 `references/webpage.md`。

## AI 报告流程

1. 确认：哪份问卷、时间范围、关注题目、用途。
2. 调用 `get_report_guide`。
3. 取数：
   - `get_survey` 看总量；
   - `get_stats` 拿汇总；
   - `get_report_data` 一次拿统计、交叉表和抽样文本；
   - 需要核对时再用 `list_responses`。
4. 按固定 7 节生成 Markdown：

   1. 执行摘要
   2. 样本与方法
   3. 关键指标
   4. 分题洞察
   5. 交叉分析
   6. 开放题主题
   7. 结论与建议

5. 用户确认后，发布为网页（`create_webpage`）或保存为本地文件。

报告必须写明样本量、时间范围、文本是否抽样、多选题百分比口径、交叉分析口径和局限性。详细规范见 `references/report.md`。

## 约束

- 发布、关闭前必须让用户明确确认。
- 只操作当前用户自己的内容；遇到 404/403 如实告知，不要猜测。
- 原始答卷和文本可能含个人信息：不要外传，不要写进公开报告。
- 不要把网页 HTML 整段复述给用户，只说明改动。
- 401 表示 Token 无效或过期，引导用户到平台“API Token”页面重新生成。

## 示例

### 满意度问卷

用户：“帮我做一份 10 题左右的员工满意度问卷，匿名。”

1. 生成题目并确认。
2. `create_survey`。
3. 用户确认后 `publish_survey`。
4. 返回链接。

### 交叉分析

用户：“看看男女对服务员的偏好有没有差异。”

1. `get_survey` 找到“性别”和“最喜欢的服务员”的题目 ID。
2. `cross_tabulate`。
3. 用 `row_percent` 和 `col_percent` 解读，说明多选口径。

### 产品介绍页

用户：“做一个产品介绍页，带一张销量柱状图。”

1. `get_webpage_guide`。
2. 生成单文件 HTML，ECharts 从 `g.alicdn.com` 固定版本引入。
3. 用户确认后 `create_webpage` → `publish_survey`。

### 生成报告

用户：“给这份问卷生成分析报告。”

1. `get_report_guide`。
2. `get_report_data`，对关键题加 `cross_tabs`。
3. 按 7 节结构生成报告。
4. 用户确认后发布为网页。

## 参考文件

- `references/usage.md`：平台操作手册
- `references/webpage.md`：网页生成规范
- `references/report.md`：AI 报告规范
- `references/templates/`：网页模板
