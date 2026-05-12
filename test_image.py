#!/usr/bin/env python3
"""Test inserting image into Feishu document."""
import requests, json, subprocess, time, base64, os, sys

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
TARGET_DOC = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

def get_token():
    r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                      json={"app_id": APP_ID, "app_secret": APP_SECRET})
    return r.json()["tenant_access_token"]

token = get_token()
print("Token OK")

# Generate PNG
diagram = """stateDiagram-v2
    [*] --> LaneFollowing
    LaneFollowing --> LaneChanging: FixLaneChangeState
    LaneChanging --> LaneFollowing: Complete
    LaneChanging --> Cancelling: fallback triggered
    LaneChanging --> LaneChangeStuck: stuck > 90s
    Cancelling --> LaneFollowing: Returned
    Cancelling --> FallbackStuck: stuck > 90s
    LaneChangeStuck --> LaneFollowing: Complete
    FallbackStuck --> LaneFollowing: Returned"""

encoded = base64.b64encode(diagram.encode()).decode()
r = requests.get(f"https://mermaid.ink/svg/{encoded}")
svg_path = "/tmp/state_machine_mv.svg"
with open(svg_path, "w") as f:
    f.write(r.text)

import cairosvg
png_path = "/tmp/state_machine_mv.png"
cairosvg.svg2png(url=svg_path, write_to=png_path)
png_size = os.path.getsize(png_path)
print(f"PNG: {png_size} bytes")

# Upload and test different parent types
for parent_type in ["docx_image", "docx", "file"]:
    with open(png_path, "rb") as f:
        r = requests.post(
            f"{BASE}/open-apis/drive/v1/medias/upload_all",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("diagram.png", f, "image/png")},
            data={"file_name": "diagram.png", "parent_type": parent_type,
                  "parent_node": TARGET_DOC, "size": str(png_size)})
    result = r.json()
    if result.get("code") == 0:
        ft = result["data"]["file_token"]
        print(f"  Upload({parent_type}): token={ft[:20]}...")
        
        for fmt_desc, fmt in [
            ("basic", {"token": ft, "width": 1460, "height": 220, "scale": 1}),
            ("no_scale", {"token": ft, "width": 1460, "height": 220}),
            ("token_only", {"token": ft}),
        ]:
            r2 = requests.post(
                f"{BASE}/open-apis/docx/v1/documents/{TARGET_DOC}/blocks/{TARGET_DOC}/children",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={"children": [{"block_type": 27, "image": fmt}], "index": -1})
            res = r2.json()
            status = "OK" if res.get("code") == 0 else f"FAIL({res.get('msg','')})"
            print(f"    {fmt_desc}: {status}")

# Try import approach to get working token
print("\nImport approach...")
with open(png_path, "rb") as f:
    b64_data = base64.b64encode(f.read()).decode()

md = f"# Test\n\n![img](data:image/png;base64,{b64_data})\n"
proc = subprocess.Popen(
    ["lark-mcp","mcp","--app-id",APP_ID,"--app-secret",APP_SECRET,"-m","stdio"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize",
    "params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"t","version":"1"}}})+"\n")
proc.stdin.flush()
time.sleep(0.5)
req = json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call",
    "params":{"name":"docx_builtin_import","arguments":{"data":{"markdown":md,"file_name":"test2"}}}})
proc.stdin.write(req+"\n")
proc.stdin.flush()
proc.stdin.close()

import_doc_id = None
for line in proc.stdout.read().strip().split("\n"):
    try:
        data = json.loads(line)
        if "result" in data and "content" in data["result"]:
            c = json.loads(data["result"]["content"][0]["text"])
            import_doc_id = c["result"]["url"].split("/")[-1]
    except:
        pass

if import_doc_id:
    print(f"  Imported doc: {import_doc_id}")
    r = requests.get(f"{BASE}/open-apis/docx/v1/documents/{import_doc_id}/blocks/{import_doc_id}/children?page_size=50",
                     headers={"Authorization": f"Bearer {token}"})
    for item in r.json().get("data",{}).get("items",[]):
        if item.get("block_type") == 27:
            img = item.get("image", {})
            ft = img.get("token","")
            print(f"  Import image: {ft[:20]}...")
            r2 = requests.post(
                f"{BASE}/open-apis/docx/v1/documents/{TARGET_DOC}/blocks/{TARGET_DOC}/children",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={"children": [{"block_type": 27, "image": img}], "index": -1})
            res = r2.json()
            print(f"  Insert import token: code={res.get('code')} msg={res.get('msg','')}")
