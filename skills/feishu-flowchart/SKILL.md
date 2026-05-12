---
name: feishu-flowchart
description: 在飞书文档中创建和操作文本绘图（流程图）。通过飞书 add_ons block（type 40）插入 mermaid 图表，支持状态机图、流程图等。使用场景：用户要求在飞书文档中添加流程图、状态机图、决策图等可编辑的图表。
---

# 飞书文本绘图（流程图）

## 概述

飞书支持通过 **文本绘图插件**（add_ons block, type=40）在文档中嵌入可编辑的 mermaid 流程图。该方式比图片更优：可编辑、可更新、渲染效果好。

## 创建文本绘图

### 方式 1：插入到指定文档

```python
import requests, json

# 准备 mermaid 代码
mermaid_code = """stateDiagram-v2
    [*] --> LaneFollow
    LaneFollow --> LaneChanging: FixLaneChangeState
    LaneChanging --> LaneFollow: Complete
    LaneChanging --> Cancelling: fallback_executed
    LaneChanging --> LaneChangeStuck: stuck > 90s
    Cancelling --> LaneFollow: Returned
    Cancelling --> FallbackStuck: stuck > 90s
    LaneChangeStuck --> LaneFollow: 完成变道
    FallbackStuck --> LaneFollow: Returned"""

record = json.dumps({
    "data": mermaid_code,
    "theme": "default",
    "view": "codeChart"
})

add_on = {
    "component_type_id": "blk_631fefbbae02400430b8f9f4",
    "component_id": "",
    "record": record
}

payload = {
    "children": [{"block_type": 40, "add_ons": add_on}],
    "index": -1  # -1 = 末尾, 也可填具体位置
}

r = requests.post(
    f"https://open.feishu.cn/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json=payload
)
```

### 方式 2：生成可编辑的源文件（给用户自己导入）

使用 `scripts/generate_flowchart.py` 生成桌面文件：
- `状态机流程图.md` — VS Code 打开可预览 mermaid
- `fallback决策流程图.md` — 同上
- `.mmd` 文件 — mermaid 纯源码
- `.svg` 文件 — 浏览器打开截图

## 读取已有文本绘图

文本绘图的 mermaid 代码存在 `add_ons.record.data` 字段：

```python
r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children?page_size=500",
    headers={"Authorization": f"Bearer {token}"})
items = r.json().get("data", {}).get("items", [])
for item in items:
    if item.get("block_type") == 40:
        record = json.loads(item["add_ons"]["record"])
        mermaid_code = record["data"]
        print(mermaid_code)
```

## 更新已有文本绘图

更新需要两步操作（API 不支持直接 PATCH add_ons）：

1. **删除旧 block**（通过 batch_delete 按索引）
2. **新建 block** 带新内容

```python
# 1. 删除旧的
requests.delete(
    f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children/batch_delete",
    headers={"Authorization": f"Bearer {token}"},
    json={"start_index": old_index, "end_index": old_index + 1})

# 2. 建新的（用上面"创建文本绘图"的代码）
```

## Mermaid 模板

### 状态机图

```mermaid
stateDiagram-v2
    [*] --> StateA
    StateA --> StateB: trigger
    StateB --> StateA: revert
    StateB --> [*]: done
```

### 流程图（决策树）

```mermaid
flowchart TD
    Start --> Decision{条件?}
    Decision -->|是| ActionA[执行A]
    Decision -->|否| ActionB[执行B]
    ActionA --> End
    ActionB --> End
```

### 时序图

```mermaid
sequenceDiagram
    A->>B: 请求
    B-->>A: 响应
```

## 技术参考

| 参数 | 值 | 说明 |
|------|-----|------|
| block_type | 40 | Add-ons 块 |
| component_type_id | blk_631fefbbae02400430b8f9f4 | 文本绘图插件的 ID |
| record | JSON 字符串 | 含 `data`(mermaid代码)、`theme`、`view` |
| theme | "default" | 图表主题 |
| view | "codeChart" | 渲染模式 |
