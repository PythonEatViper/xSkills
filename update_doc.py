#!/usr/bin/env python3
"""Update Feishu document with proper text blocks (bolding for headings)."""

import requests, json, re, time, sys

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

def text_block(content, bold=False):
    return {
        "block_type": 2,
        "text": {
            "elements": [{"text_run": {"content": content[:2000], "text_element_style": {"bold": bold}}}],
            "style": {"align": 1} if bold else {}
        }
    }

# Get token
r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]
print("Token obtained")

# Read markdown
with open("feishu_doc.md", "r") as f:
    md = f.read()

# Parse blocks
blocks = []
for line in md.split("\n"):
    line = line.strip()
    if not line:
        continue
    if line.startswith("# ") and not line.startswith("## "):
        blocks.append(text_block(line[2:].strip(), True))
    elif line.startswith("## "):
        blocks.append(text_block(line[3:].strip(), True))
    elif line.startswith("### ") or line.startswith("#### "):
        content = re.sub(r"^#{1,4}\s+", "", line)
        blocks.append(text_block(content, True))
    elif line.startswith("- ") or line.startswith("* "):
        content = re.sub(r"^[-*]\s+", "", line)
        content = re.sub(r"\*\*(.+?)\*\*", r"\1", content)
        content = re.sub(r"`(.+?)`", r"\1", content)
        blocks.append(text_block("\u2022 " + content))
    elif re.match(r"^\d+[\.\uff09\s]", line):
        content = re.sub(r"^\d+[\.\uff09\s]+", "", line)
        content = re.sub(r"\*\*(.+?)\*\*", r"\1", content)
        content = re.sub(r"`(.+?)`", r"\1", content)
        blocks.append(text_block(content))
    elif line.startswith("|") and "---" not in line:
        content = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        content = re.sub(r"`(.+?)`", r"\1", content)
        blocks.append(text_block(content))
    elif line.strip():
        content = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        content = re.sub(r"`(.+?)`", r"\1", content)
        content = re.sub(r"<[^>]+>", "", content)
        blocks.append(text_block(content))

print(f"Parsed {len(blocks)} blocks")

# Delete existing children
r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children?page_size=500",
                 headers={"Authorization": f"Bearer {token}"})
children = r.json().get("data", {}).get("items", [])
print(f"Deleting {len(children)} existing blocks...")
for c in children:
    bid = c["block_id"]
    requests.delete(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children/{bid}",
                    headers={"Authorization": f"Bearer {token}"})
    time.sleep(0.02)

time.sleep(0.5)
print("Delete done")

# Add blocks in batches
ok, fail = 0, 0
for i in range(0, len(blocks), 30):
    batch = blocks[i:i+30]
    r = requests.post(f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      json={"children": batch, "index": -1})
    result = r.json()
    if result.get("code") == 0:
        ok += len(batch)
        print(f"  Batch {i//30+1}: OK ({len(batch)} blocks)")
    else:
        fail += len(batch)
        print(f"  Batch {i//30+1}: FAIL - {result.get('msg','')}")
    time.sleep(0.15)

print(f"\nDone! OK: {ok}, Failed: {fail}")
