#!/usr/bin/env python3
"""Step-by-step debug of image upload and insertion into GChm."""
import requests, json, base64, os, cairosvg

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
BASE = "https://open.feishu.cn"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
INTERNAL = "LTYJdsP3NoHeqpxEGZhcB2hYnyf"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

# Generate diagram
diagram = """stateDiagram-v2
    [*] --> A
    A --> B: test
    B --> [*]"""

encoded = base64.b64encode(diagram.encode()).decode()
r = requests.get(f"https://mermaid.ink/svg/{encoded}")
cairosvg.svg2png(bytestring=r.text, write_to="/tmp/debug.png")
png_size = os.path.getsize("/tmp/debug.png")
print(f"1. PNG: {png_size} bytes")

# Step 2: Upload to EACH possible parent, and test the token
for label, parent_id in [
    ("GChm_direct", DOC_ID),
    ("LTYJ_internal", INTERNAL),
]:
    print(f"\n=== Upload to {label} ({parent_id}) ===")
    with open("/tmp/debug.png", "rb") as f:
        r = requests.post(f"{BASE}/open-apis/drive/v1/medias/upload_all",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("d.png", f, "image/png")},
            data={"file_name": "d.png", "parent_type": "docx_image",
                  "parent_node": parent_id, "size": str(png_size)})
    upload_result = r.json()
    print(f"  Upload: code={upload_result.get('code')} msg={upload_result.get('msg','')}")
    if upload_result.get("code") != 0:
        continue
    ft = upload_result["data"]["file_token"]
    print(f"  File token: {ft}")

    # Step 3: Insert image block
    r = requests.post(f"{BASE}/open-apis/docx/v1/documents/{parent_id}/blocks/{parent_id}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": {"file_token": ft}}], "index": -1})
    insert_result = r.json()
    print(f"  Insert: code={insert_result.get('code')} msg={insert_result.get('msg','')}")

    if insert_result.get("code") == 0:
        # Check what was actually created
        inserted = insert_result["data"]["children"][0]
        img_data = inserted.get("image", {})
        print(f"  Inserted token: '{img_data.get('token','')}'")
        print(f"  Inserted file_token: '{img_data.get('file_token','')}'")
        print(f"  Full image data: {json.dumps(img_data, ensure_ascii=False)[:300]}")
        
        # Read the doc back to verify
        r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{parent_id}/blocks/{parent_id}/children?page_size=500",
            headers={"Authorization": f"Bearer {token}"})
        items = r.json().get("data", {}).get("items", [])
        last_img = None
        for item in reversed(items):
            if item.get("block_type") == 27:
                last_img = item.get("image", {})
                break
        if last_img:
            print(f"  Readback: token='{last_img.get('token','')}' file_token='{last_img.get('file_token','')}'")
            print(f"  Full: {json.dumps(last_img, ensure_ascii=False)[:300]}")
