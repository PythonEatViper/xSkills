#!/usr/bin/env python3
"""Test image upload with extra drive_route_token parameter."""
import requests, json, base64, os

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
BASE = "https://open.feishu.cn"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
INTERNAL = "LTYJdsP3NoHeqpxEGZhcB2hYnyf"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

png_size = os.path.getsize("/tmp/sm_final.png")
print(f"PNG: {png_size} bytes")

# Try upload with extra drive_route_token
with open("/tmp/sm_final.png", "rb") as f:
    r = requests.post(f"{BASE}/open-apis/drive/v1/medias/upload_all",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("d.png", f, "image/png")},
        data={
            "file_name": "d.png",
            "parent_type": "docx_image",
            "parent_node": INTERNAL,
            "size": str(png_size),
            "extra": json.dumps({"drive_route_token": INTERNAL})
        })
result = r.json()
print(f"Upload: code={result.get('code')} msg={result.get('msg','')}")

if result.get("code") == 0:
    ft = result["data"]["file_token"]
    print(f"Token: {ft}")
    
    # Try file_token field
    r = requests.post(f"{BASE}/open-apis/docx/v1/documents/{INTERNAL}/blocks/{INTERNAL}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": {"file_token": ft}}], "index": -1})
    res = r.json()
    print(f"Insert file_token: code={res.get('code')}")
    if res.get("code") == 0:
        img = res["data"]["children"][0].get("image", {})
        print(f"  result: token='{img.get('token','')}'")
    
    # Also try token field
    r = requests.post(f"{BASE}/open-apis/docx/v1/documents/{INTERNAL}/blocks/{INTERNAL}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": {"token": ft}}], "index": -1})
    res = r.json()
    print(f"Insert token: code={res.get('code')}")
    if res.get("code") == 0:
        img = res["data"]["children"][0].get("image", {})
        print(f"  result: token='{img.get('token','')}'")
