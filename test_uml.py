#!/usr/bin/env python3
"""Test inserting UML diagram and image blocks into Feishu document."""
import requests, json, subprocess, time, base64

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

# Try UML diagram blocks
tests = [
    ("UML_1", {"block_type": 21, "uml": {"diagram_type": 1, "content": "A->B: hello"}}),
    ("UML_2", {"block_type": 21, "uml": {"diagram_type": "state_diagram", "content": "A->B"}}),
]

for name, block in tests:
    r = requests.post(
        f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [block], "index": -1}
    )
    result = r.json()
    print(f"{name}: code={result.get('code')} msg={result.get('msg','')}")
