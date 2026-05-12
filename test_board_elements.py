#!/usr/bin/env python3
"""Create a board with flowchart elements in Feishu doc."""
import requests, json

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]
print("Token OK")

# Step 1: Create a board block in the document
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
r = requests.post(
    f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json={"children": [{"block_type": 43, "board": {}}], "index": -1})
result = r.json()
board_token = result["data"]["children"][0].get("board", {}).get("token", "")
print(f"Board token: {board_token}")

# Step 2: Add elements to the board
# The board API endpoints
for endpoint, method, payload in [
    # Try creating shapes on the board
    (f"{BASE}/open-apis/board/v1/boards/{board_token}/elements", "POST",
     {"type": "rectangle", "x": 100, "y": 100, "width": 120, "height": 50, "text": "LaneFollowing"}),
    (f"{BASE}/open-apis/docx/v1/boards/{board_token}/elements", "POST",
     [{"type": "rect", "x": 100, "y": 100, "w": 120, "h": 50, "text": {"content": "LaneFollowing"}}]),
]:
    try:
        if method == "POST":
            r = requests.post(endpoint, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, json=payload)
        else:
            r = requests.get(endpoint, headers={"Authorization": f"Bearer {token}"})
        print(f"{method} {endpoint[:70]}: {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"Error: {e}")
