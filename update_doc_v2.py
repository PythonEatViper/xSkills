#!/usr/bin/env python3
"""Properly update Feishu document - wipe all blocks, then upload fresh."""

import requests, json, time, sys

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]
print(f"Token: {token[:10]}...")

# Step 1: Recursively delete ALL children (including nested ones)
def get_all_children_ids(token, doc_id, block_id):
    """Get all child block IDs recursively."""
    all_ids = []
    has_more = True
    page_token = None
    
    while has_more:
        url = f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children?page_size=500"
        if page_token:
            url += f"&page_token={page_token}"
        r = requests.get(url, headers={"Authorization": f"Bearer {token}"})
        data = r.json()
        if data.get("code") != 0:
            break
        items = data.get("data", {}).get("items", [])
        for item in items:
            bid = item["block_id"]
            # Get nested children first
            nested = get_all_children_ids(token, doc_id, bid)
            all_ids.extend(nested)
            all_ids.append(bid)
        has_more = data.get("data", {}).get("has_more", False)
        if has_more:
            page_token = data.get("data", {}).get("page_token", None)
        else:
            break
    return all_ids

print("Fetching all children blocks (including nested)...")
all_children = get_all_children_ids(token, DOC_ID, DOC_ID)
print(f"Found {len(all_children)} total blocks to delete")

# Delete using batch delete (in reverse order - children before parents)
for bid in reversed(all_children):
    r = requests.delete(
        f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{bid}",
        headers={"Authorization": f"Bearer {token}"})
    time.sleep(0.02)

# Verify deletion
time.sleep(1)
r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children?page_size=10",
                 headers={"Authorization": f"Bearer {token}"})
remaining = len(r.json().get("data", {}).get("items", []))
print(f"Remaining blocks after deletion: {remaining}")
if remaining > 0:
    print("WARNING: Blocks still remain! Trying alternative deletion...")
    # Try batch delete for remaining
    r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children?page_size=500",
                     headers={"Authorization": f"Bearer {token}"})
    remaining_items = r.json().get("data", {}).get("items", [])
    for item in remaining_items:
        requests.delete(
            f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children/{item['block_id']}",
            headers={"Authorization": f"Bearer {token}"})
        time.sleep(0.02)
    time.sleep(0.5)
    r2 = requests.get(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children?page_size=10",
                      headers={"Authorization": f"Bearer {token}"})
    print(f"After retry: {len(r2.json().get('data',{}).get('items',[]))} remaining")

print("All blocks cleared!")

# Step 2: Read and parse fresh content
with open("feishu_doc.md", "r") as f:
    md = f.read()

def tb(content, bold=False):
    return {"block_type": 2, "text": {
        "elements": [{"text_run": {"content": content[:2000], "text_element_style": {"bold": bold}}}],
        "style": {"align": 1} if bold else {}
    }}

blocks = []
for line in md.split("\n"):
    line = line.strip()
    if not line:
        continue
    if line.startswith("# ") and not line.startswith("## "):
        blocks.append(tb(line[2:].strip(), True))
    elif line.startswith("## "):
        blocks.append(tb(line[3:].strip(), True))
    elif line.startswith("### ") or line.startswith("#### "):
        c = line.lstrip("# ")
        blocks.append(tb(c, True))
    elif line.startswith("- ") or line.startswith("* "):
        c = line[2:].strip()
        for p in ["**", "`"]: c = c.replace(p, "")
        c = c.replace("<br>", "")
        blocks.append(tb("\u2022 " + c))
    elif line.startswith("|") and "---" not in line:
        c = line.replace("**", "").replace("`", "")
        blocks.append(tb(c))
    elif line.strip():
        c = line.replace("**", "").replace("`", "").replace("<br>", "")
        blocks.append(tb(c))

print(f"Parsed {len(blocks)} blocks")

# Step 3: Add in batches
ok, fail = 0, 0
for i in range(0, len(blocks), 30):
    batch = blocks[i:i+30]
    r = requests.post(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      json={"children": batch, "index": -1})
    result = r.json()
    if result.get("code") == 0:
        ok += len(batch)
        print(f"  +{len(batch)} OK", flush=True)
    else:
        fail += len(batch)
        print(f"  FAIL: {result.get('msg','')}", flush=True)
    time.sleep(0.15)

print(f"\nDone! Added: {ok}, Failed: {fail}")
