#!/usr/bin/env python3
"""
Feishu Document Writer - put content into a Feishu document.
Converts markdown to Feishu blocks and uploads via the REST API.

Usage:
  python3 feishu_write.py <document_id> <markdown_file>
  python3 feishu_write.py <document_id> <markdown_file> --append  # don't clear, just append
  python3 feishu_write.py --create <markdown_file>  # create a new document
"""

import requests, json, re, time, sys, os

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
BASE = "https://open.feishu.cn"

def get_token():
    r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                      json={"app_id": APP_ID, "app_secret": APP_SECRET})
    return r.json()["tenant_access_token"]

def clean_content(content):
    """Clean markdown formatting from content."""
    for p in ["**", "`", "<br>"]:
        content = content.replace(p, "")
    return content[:2000]

def heading_block(content, block_type, type_key):
    """Create a heading block (type 3=H1, 4=H2, 5=H3)."""
    return {
        "block_type": block_type,
        type_key: {
            "elements": [{"text_run": {"content": clean_content(content), "text_element_style": {}}}],
            "style": {}
        }
    }

def text_block(content):
    return {
        "block_type": 2,
        "text": {
            "elements": [{"text_run": {"content": clean_content(content), "text_element_style": {}}}],
            "style": {}
        }
    }

def parse_markdown(filepath):
    """Parse markdown file into a list of Feishu blocks with proper heading types."""
    with open(filepath, "r") as f:
        md = f.read()
    
    blocks = []
    for line in md.split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("# ") and not line.startswith("## "):
            blocks.append(heading_block(line[2:], 3, "heading1"))
        elif line.startswith("## "):
            blocks.append(heading_block(line[3:], 4, "heading2"))
        elif line.startswith("### ") or line.startswith("#### "):
            blocks.append(heading_block(line.lstrip("# "), 5, "heading3"))
        elif line.startswith("- ") or line.startswith("* "):
            c = line[2:].strip()
            for p in ["**", "`", "<br>"]: c = c.replace(p, "")
            blocks.append(text_block("\u2022 " + c))
        elif line.startswith("|") and "---" not in line:
            c = line.replace("**", "").replace("`", "")
            blocks.append(text_block(c))
        elif line.strip():
            c = line.replace("**", "").replace("`", "").replace("<br>", "")
            blocks.append(text_block(c))
    return blocks

def clear_document(token, doc_id):
    """Delete all children blocks of a document."""
    for iteration in range(100):
        r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children?page_size=500",
                         headers={"Authorization": f"Bearer {token}"})
        items = r.json().get("data", {}).get("items", [])
        if not items:
            print(f"  Cleared after {iteration} batch deletions")
            return True
        to_delete = min(len(items), 50)
        r = requests.delete(f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children/batch_delete",
                            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                            json={"start_index": 0, "end_index": to_delete})
        if r.json().get("code") != 0:
            print(f"  Batch delete failed, trying individual deletes...")
            for item in items[:10]:
                requests.delete(f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children/{item['block_id']}",
                                headers={"Authorization": f"Bearer {token}"})
                time.sleep(0.03)
            time.sleep(0.3)
        else:
            time.sleep(0.25)
    return False

def write_blocks(token, doc_id, blocks, append=False):
    """Write blocks to document, optionally clearing first."""
    if not append:
        print("Clearing existing content...")
        clear_document(token, doc_id)
        time.sleep(0.5)
    
    print(f"Writing {len(blocks)} blocks...")
    ok, fail = 0, 0
    for i in range(0, len(blocks), 30):
        batch = blocks[i:i+30]
        r = requests.post(f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children",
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
    return ok, fail

def create_document(token, title):
    """Create a new blank document."""
    r = requests.post(f"{BASE}/open-apis/docx/v1/documents",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      json={"title": title})
    result = r.json()
    if result.get("code") == 0:
        return result["data"]["document"]["document_id"]
    else:
        print(f"Create document failed: {result.get('msg','')}")
        return None

def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    
    token = get_token()
    
    if args[0] == "--create":
        if len(args) < 2:
            print("Usage: --create <markdown_file> [title]")
            sys.exit(1)
        title = args[2] if len(args) > 2 else os.path.splitext(os.path.basename(args[1]))[0]
        doc_id = create_document(token, title)
        if not doc_id:
            sys.exit(1)
        print(f"Created document: {doc_id}")
        blocks = parse_markdown(args[1])
        ok, fail = write_blocks(token, doc_id, blocks)
        print(f"Document ID: {doc_id}")
    else:
        doc_id = args[0]
        md_file = args[1]
        append = "--append" in args
        blocks = parse_markdown(md_file)
        ok, fail = write_blocks(token, doc_id, blocks, append)
    
    print(f"Done! {ok} blocks written, {fail} failed.")

if __name__ == "__main__":
    main()
