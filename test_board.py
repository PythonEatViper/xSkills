#!/usr/bin/env python3
"""Try to create a board/diagram block in Feishu doc."""
import requests, json

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
INTERNAL_DOC = "LTYJdsP3NoHeqpxEGZhcB2hYnyf"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

# Try creating a board
for url, payload in [
    # Try board API
    (f"{BASE}/open-apis/board/v1/boards", {}),
    (f"{BASE}/open-apis/docx/v1/boards", {"title": "State Machine"}),
    # Try inserting a board block with just token
    (f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
     {"children": [{"block_type": 43, "board": {}}], "index": -1}),
    (f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
     {"children": [{"block_type": 21, "uml": {"diagram_type": "state_diagram", "content": "A->B"}}], "index": -1}),
]:
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, json=payload)
        print(f"POST {url[:60]}: {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"POST {url[:60]}: Error {e}")
