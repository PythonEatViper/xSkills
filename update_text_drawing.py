#!/usr/bin/env python3
"""Update the text drawing add-on block in GChm wiki."""
import requests, json

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BLOCK_ID = "Fq6XdQXbVoxcgVxmv9dcTsMlngh"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

# New content: replace state machine with an enhanced version
new_record = {
    "data": """stateDiagram-v2
    [*] --> LaneFollowing
    LaneFollowing --> LaneChanging: FixLaneChangeState
    LaneChanging --> LaneFollowing: Complete
    LaneChanging --> Cancelling: fallback_executed
    LaneChanging --> LaneChangeStuck: stuck > 90s
    Cancelling --> LaneFollowing: Returned (>=3s, lat<0.5m)
    Cancelling --> FallbackStuck: stuck > 90s
    LaneChangeStuck --> LaneFollowing: 完成变道继续
    FallbackStuck --> LaneFollowing: 回退完成继续""",
    "theme": "default",
    "view": "codeChart"
}

payload = {
    "update_add_ons": {
        "component_id": "",
        "component_type_id": "blk_631fefbbae02400430b8f9f4",
        "record": json.dumps(new_record)
    }
}

r = requests.patch(
    f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{BLOCK_ID}",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json=payload
)
result = r.json()
print(f"code={result.get('code')} msg={result.get('msg','')}")
if result.get("code") == 0:
    print("✅ 文本绘图已更新！")
    print("刷新 GChm wiki 页面查看效果。")
