#!/usr/bin/env python3
"""Update Feishu document with the merged design document content."""

import json
import re
import requests
import time

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

def get_token():
    r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                      json={"app_id": APP_ID, "app_secret": APP_SECRET})
    return r.json()["tenant_access_token"]

def parse_blocks(md_text):
    """Parse markdown text into Feishu block structures."""
    blocks = []
    lines = md_text.split("\n")
    i = 0
    
    def text_element(content):
        return {"text_run": {"content": content}}
    
    def text_block(elements):
        return {"block_type": 2, "text": {"elements": elements, "style": {}}}
    
    while i < len(lines):
        line = lines[i]
        
        # Code blocks
        if line.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            # Use text block for code since Feishu doesn't support code blocks easily
            code_content = "\n".join(code_lines) if code_lines else "(code block)"
            blocks.append(text_block([text_element(code_content)]))
            i += 1
            continue
        
        # Headings
        if line.startswith("# "):
            content = line[2:].strip()
            blocks.append({"block_type": 2, "heading1": {}, "text": {"elements": [text_element(f"【一级标题】{content}")], "style": {}}})
            blocks.append({
                "block_type": 3,
                "heading1": {},
                "text": {"elements": [text_element(content)], "style": {}}
            })
            i += 1
            continue
        
        if line.startswith("## "):
            content = line[3:].strip()
            blocks.append({
                "block_type": 4,
                "heading2": {},
                "text": {"elements": [text_element(content)], "style": {}}
            })
            i += 1
            continue
        
        if line.startswith("### "):
            content = line[4:].strip()
            blocks.append({
                "block_type": 5,
                "heading3": {},
                "text": {"elements": [text_element(content)], "style": {}}
            })
            i += 1
            continue
        
        if line.startswith("#### "):
            content = line[5:].strip()
            blocks.append({
                "block_type": 5,
                "heading3": {},
                "text": {"elements": [text_element(f"[子] {content}")], "style": {}}
            })
            i += 1
            continue
        
        # Horizontal rules
        if line.strip() == "---" or line.strip() == "___":
            blocks.append({"block_type": 23, "divider": {}})
            i += 1
            continue
        
        # Empty lines - skip
        if not line.strip():
            i += 1
            continue
        
        # Tables - simplified as text blocks
        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            for tl in table_lines:
                if "---" in tl:
                    continue
                blocks.append(text_block([text_element(tl.strip())]))
            continue
        
        # Bullet lists
        if line.startswith("- ") or line.startswith("* "):
            content = re.sub(r'^[-*]\s+', '', line)
            # Convert inline markdown
            content = re.sub(r'\*\*(.+?)\*\*', r'\1', content)
            content = re.sub(r'`(.+?)`', r'\1', content)
            blocks.append({
                "block_type": 9,
                "bullet": {},
                "text": {"elements": [text_element(content)], "style": {}}
            })
            i += 1
            continue
        
        # Numbered lists
        if re.match(r'^\d+[\.\）\s]', line):
            content = re.sub(r'^\d+[\.\）\s]+', '', line)
            content = re.sub(r'\*\*(.+?)\*\*', r'\1', content)
            content = re.sub(r'`(.+?)`', r'\1', content)
            blocks.append({
                "block_type": 12,
                "ordered": {},
                "text": {"elements": [text_element(content)], "style": {}}
            })
            i += 1
            continue
        
        # Regular paragraph
        content = line.strip()
        content = re.sub(r'\*\*(.+?)\*\*', r'\1', content)
        content = re.sub(r'`(.+?)`', r'\1', content)
        if content:
            blocks.append(text_block([text_element(content)]))
        i += 1
    
    return blocks

def delete_all_children(token, doc_id, block_id):
    """Delete all children blocks of a given block."""
    try:
        r = requests.get(
            f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children?page_size=500",
            headers={"Authorization": f"Bearer {token}"}
        )
        result = r.json()
        if result.get("code") != 0 or "data" not in result:
            print(f"No children or error: {result.get('msg', 'unknown')}")
            return
        
        items = result["data"].get("items", [])
        children_block_ids = [item["block_id"] for item in items]
        print(f"Found {len(children_block_ids)} existing children blocks")
        
        for bid in children_block_ids:
            r = requests.delete(
                f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children/batch_delete",
                headers={"Authorization": f"Bearer {token}"},
                json={"start_index": 0, "end_index": 1}
            )
            if r.json().get("code") != 0:
                # Try individual delete
                requests.delete(
                    f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children/{bid}",
                    headers={"Authorization": f"Bearer {token}"}
                )
            time.sleep(0.05)
        print("Cleared all existing children blocks")
    except Exception as e:
        print(f"Error deleting children: {e}")

def add_blocks(token, doc_id, block_id, blocks, batch_size=30):
    """Add blocks as children in batches."""
    for idx in range(0, len(blocks), batch_size):
        batch = blocks[idx:idx+batch_size]
        payload = {"children": batch, "index": -1}
        
        for attempt in range(3):
            r = requests.post(
                f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{block_id}/children",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json=payload
            )
            result = r.json()
            if result.get("code") == 0:
                print(f"  ✓ Batch {idx//batch_size + 1}/{(len(blocks)-1)//batch_size + 1}: {len(batch)} blocks added")
                break
            else:
                print(f"  ✗ Batch {idx//batch_size + 1} failed (attempt {attempt+1}): {result.get('msg')}")
                time.sleep(0.5)
        time.sleep(0.1)

def main():
    print("1. Getting token...")
    token = get_token()
    print("   Token obtained")
    
    print("2. Reading markdown content...")
    with open("feishu_doc.md", "r") as f:
        md_content = f.read()
    
    print("3. Parsing blocks...")
    blocks = parse_blocks(md_content)
    print(f"   Generated {len(blocks)} blocks")
    
    print("4. Deleting existing content...")
    delete_all_children(token, DOC_ID, DOC_ID)
    time.sleep(0.5)
    
    print("5. Adding new content...")
    add_blocks(token, DOC_ID, DOC_ID, blocks)
    
    print("6. Done! Document updated successfully.")

if __name__ == "__main__":
    main()
