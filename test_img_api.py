#!/usr/bin/env python3
"""Test inserting image variants into Feishu doc."""
import requests, os

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

# Try different image block formats
for name, image in [
    ("token_only", {"token": "KQT7bnOI3owt4jx87zicoMfvnxB"}),
    ("file_token", {"file_token": "KQT7bnOI3owt4jx87zicoMfvnxB"}),
    ("both", {"token": "KQT7bnOI3owt4jx87zicoMfvnxB", "file_token": "KQT7bnOI3owt4jx87zicoMfvnxB"}),
    ("with_size", {"token": "KQT7bnOI3owt4jx87zicoMfvnxB", "width": 1460, "height": 220}),
    ("with_scale", {"token": "KQT7bnOI3owt4jx87zicoMfvnxB", "width": 1460, "height": 220, "scale": 1}),
]:
    r = requests.post(
        f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": image}], "index": -1})
    res = r.json()
    print(f"{name}: code={res.get('code')} {res.get('msg','')}")

# Upload fresh and try
with open("/tmp/test_diagram.png", "rb") as f:
    r = requests.post(
        f"{BASE}/open-apis/drive/v1/medias/upload_all",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("d.png", f, "image/png")},
        data={"file_name": "d.png", "parent_type": "docx_image",
              "parent_node": DOC_ID, "size": str(os.path.getsize("/tmp/test_diagram.png"))})
ft = r.json().get("data", {}).get("file_token", "")
print(f"\nFresh upload token: {ft[:30]}...")

for name, image in [
    ("fresh_token", {"token": ft}),
    ("fresh_file_token", {"file_token": ft}),
]:
    r = requests.post(
        f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": image}], "index": -1})
    res = r.json()
    print(f"{name}: code={res.get('code')} {res.get('msg','')}")
