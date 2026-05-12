---
name: feishu-read
description: 读取飞书文档内容。通过飞书开放 API 获取文档的纯文本内容、Block 结构。使用场景：用户要求"读一下这个飞书文档"、"把这个飞书文档内容拿出来"、"看看这个 wiki 里写了什么"等涉及读取飞书文档的请求。需要飞书 App ID 和 Secret（存储在 TOOLS.md 中）。
---

# 飞书文档读取

## 流程

### 1. 获取 tenant_access_token

```bash
curl -s -X POST 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal' \
  -H 'Content-Type: application/json' \
  -d '{
    "app_id": "{{APP_ID}}",
    "app_secret": "{{APP_SECRET}}"
  }'
```

APP_ID 和 APP_SECRET 从 `TOOLS.md` 的「飞书」一节获取。

### 2. 从文档 URL 中提取 document_id

飞书文档 URL 格式：
- `https://xxx.feishu.cn/wiki/AbCdEfGhIjKlMnOpQrStUvWx` — 文档 ID 是 `/wiki/` 后面的部分
- `https://xxx.feishu.cn/docx/AbCdEfGhIjKlMnOpQrStUvWx` — 文档 ID 是 `/docx/` 后面的部分

### 3. 读取文档内容

**方式 A：获取纯文本内容（推荐，最简单）**

```bash
curl -s 'https://open.feishu.cn/open-apis/docx/v1/documents/{document_id}/raw_content' \
  -H 'Authorization: Bearer {tenant_access_token}'
```

返回文档的纯文本格式内容。

**方式 B：获取文档 Block 树结构（更详细）**

先获取文档的根 Block（page block）：

```bash
curl -s 'https://open.feishu.cn/open-apis/docx/v1/documents/{document_id}/blocks/{block_id}/children?page_size=500' \
  -H 'Authorization: Bearer {tenant_access_token}'
```

根 block_id 通常是 `document_id` 本身。

遍历返回的 block 列表读取每层子 block。

### 4. 输出给用户

将读取到的内容以清晰格式返回给用户。如果内容较长，可以保存到本地文件再展示。

## 注意事项

- tenant_access_token 有效期 2 小时，每次读取前重新获取
- 飞书文档 API 不支持匿名访问，必须带有效 token
- 如需读取 Block 的富文本格式详情，查看 block 的 `text_element` 字段
- `raw_content` 返回纯文本，最适合快速读取文档内容
