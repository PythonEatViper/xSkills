---
name: feishu-write
description: 写入和更新飞书文档。通过飞书开放 API 创建新文档、更新文档内容、追加内容。使用场景：用户要求"把这个内容写到飞书文档"、"创建一篇飞书文档"、"更新这篇 wiki"、"在文档末尾追加一段"等涉及写入飞书文档的请求。需要飞书 App ID 和 Secret（存储在 TOOLS.md 中）。
---

# 飞书文档写入

## 快速使用

> 注意：先检查 workspace 中是否有 `feishu_doc.md` 文件（临时输出文件）。

使用 `scripts/feishu_write.py` 工具脚本完成写入操作。

### 1. 更新已有文档（先清空后写入）

```bash
python3 skills/feishu-write/scripts/feishu_write.py <document_id> <markdown_file>
```

示例：将 `my_doc.md` 写入到文档 `abcXYZ...`

```bash
python3 skills/feishu-write/scripts/feishu_write.py GChmw0a90izl5Kke2ZxcXxCFnic my_doc.md
```

### 2. 追加内容到文档末尾

```bash
python3 skills/feishu-write/scripts/feishu_write.py <document_id> <markdown_file> --append
```

### 3. 创建新文档并写入内容

```bash
python3 skills/feishu-write/scripts/feishu_write.py --create <markdown_file> [标题]
```

## Markdown 格式支持

脚本将 markdown 转换为 Feishu 文本块（type=2）：

| Markdown | Feishu 效果 |
|----------|------------|
| `# 标题` | 加粗文本（模拟一级标题） |
| `## 标题` | 加粗文本（模拟二级标题） |
| `### 标题` | 加粗文本（模拟三级标题） |
| `- 列表项` | 带圆点符号的文本 |
| `普通文本` | 普通文本 |
| `| 表格 |` | 纯文本显示 |

> **注意**：当前使用纯文本块模拟标题/列表。如需使用真正的标题/列表 block type，需手动调用 Feishu REST API。

## 生成流程图 PNG（手动拖入飞书）

使用 `scripts/generate_flowchart.py` 生成状态机和 fallback 决策流程图。

```bash
python3 skills/feishu-write/scripts/generate_flowchart.py
```

输出到 `~/Desktop/`：
- `状态机流程图.png` — 5 状态转换图
- `fallback决策流程图.png` — fallback 三层决策链

**使用方式**：生成后在飞书编辑器中将 PNG 直接拖入文档。

## 附录：手动调用 REST API

如脚本无法满足需求，可直接调用飞书 API：

### 获取 token

```bash
curl -s -X POST 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal' \
  -H 'Content-Type: application/json' \
  -d '{"app_id":"{{APP_ID}}","app_secret":"{{APP_SECRET}}"}' | jq -r '.tenant_access_token'
```

APP_ID / APP_SECRET 见 `TOOLS.md`。

### 创建文档

```bash
curl -s -X POST 'https://open.feishu.cn/open-apis/docx/v1/documents' \
  -H 'Authorization: Bearer {token}' \
  -H 'Content-Type: application/json' \
  -d '{"title":"文档标题"}'
```

### 批量添加子块

```bash
curl -s -X POST 'https://open.feishu.cn/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children' \
  -H 'Authorization: Bearer {token}' \
  -H 'Content-Type: application/json' \
  -d '{"children": [...], "index": -1}'
```

### 批量删除子块（按索引范围）

```bash
curl -s -X DELETE 'https://open.feishu.cn/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children/batch_delete' \
  -H 'Authorization: Bearer {token}' \
  -H 'Content-Type: application/json' \
  -d '{"start_index": 0, "end_index": 50}'
```

## 常用文档 ID

- 变道设计文档: `GChmw0a90izl5Kke2ZxcXxCFnic`
- 设计文档模板: `CPq3wQCyCi5TTHktrqNca5xGnk0`
