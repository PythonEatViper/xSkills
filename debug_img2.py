#!/usr/bin/env python3
"""Test if import-derived image token works in wiki with file_token field."""
import requests, json, base64, os, subprocess, time

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
BASE = "https://open.feishu.cn"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

# Step 1: Create a tiny import doc with an image to get its file_token
with open("/tmp/sm_final.png", "rb") as f:
    b64 = base64.b64encode(f.read()).decode()

md = f"# test\n\n![img](data:image/png;base64,{b64})\n"

proc = subprocess.Popen(
    ["lark-mcp","mcp","--app-id",APP_ID,"--app-secret",APP_SECRET,"-m","stdio"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize",
    "params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"t","version":"1"}}})+"\n")
proc.stdin.flush()
time.sleep(0.5)
req = json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call",
    "params":{"name":"docx_builtin_import","arguments":{"data":{"markdown":md,"file_name":"imgtest"}}}})
proc.stdin.write(req+"\n")
proc.stdin.flush()
proc.stdin.close()

import_doc = None
for line in proc.stdout.read().strip().split("\n"):
    try:
        data = json.loads(line)
        if "result" in data and "content" in data["result"]:
            import_doc = json.loads(data["result"]["content"][0]["text"])["result"]["url"].split("/")[-1]
    except:
        pass

if not import_doc:
    print("Import failed!")
    exit(1)

print(f"Import doc: {import_doc}")

# Step 2: Get the image info from import doc
r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{import_doc}/blocks/{import_doc}/children?page_size=50",
                 headers={"Authorization": f"Bearer {token}"})
items = r.json().get("data",{}).get("items",[])
img_data = None
for item in items:
    if item.get("block_type") == 27:
        img_data = item.get("image", {})
        break

if not img_data:
    print("No image found in import doc!")
    exit(1)

print(f"Import image: {json.dumps(img_data, ensure_ascii=False)[:300]}")

import_token = img_data.get("token", "")
print(f"Import token: {import_token[:20]}...")

# Step 3: Try inserting into wiki using file_token (what worked for Yi5Sd)
for fmt_desc, image in [
    ("file_token", {"file_token": import_token}),
]:
    r = requests.post(
        f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": image}], "index": -1})
    res = r.json()
    print(f"\n{fmt_desc} into GChm:")
    print(f"  code={res.get('code')} msg={res.get('msg','')}")
    if res.get("code") == 0:
        created = res["data"]["children"][0].get("image", {})
        print(f"  created token: '{created.get('token','')}'")
        print(f"  created file_token: '{created.get('file_token','')}'")

# Step 4: Try inserting into import doc itself to verify the token works
for fmt_desc, image in [
    ("file_token", {"file_token": import_token}),
]:
    r = requests.post(
        f"{BASE}/open-apis/docx/v1/documents/{import_doc}/blocks/{import_doc}/children",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"children": [{"block_type": 27, "image": image}], "index": -1})
    res = r.json()
    print(f"\n{fmt_desc} into import doc (same doc as upload):")
    print(f"  code={res.get('code')} msg={res.get('msg','')}")
    if res.get("code") == 0:
        created = res["data"]["children"][0].get("image", {})
        print(f"  created token: '{created.get('token','')}'")
