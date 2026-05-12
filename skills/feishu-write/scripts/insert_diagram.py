#!/usr/bin/env python3
"""Render mermaid diagram, upload to Feishu, and insert as image block."""
import requests, json, base64, urllib.parse, time, os

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "Yi5SdN8bvodsjmx9uCucskS2nVd"
BASE = "https://open.feishu.cn"

def get_token():
    r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                      json={"app_id": APP_ID, "app_secret": APP_SECRET})
    return r.json()["tenant_access_token"]

def render_mermaid_svg(diagram_text):
    """Render a mermaid diagram to SVG via mermaid.ink."""
    encoded = base64.b64encode(diagram_text.encode()).decode()
    url = f"https://mermaid.ink/svg/{encoded}"
    r = requests.get(url)
    if r.status_code == 200:
        svg_path = "/tmp/mermaid_render.svg"
        with open(svg_path, "w") as f:
            f.write(r.text)
        return svg_path
    print(f"Render failed: HTTP {r.status_code}")
    return None

def svg_to_png(svg_path, png_path="/tmp/mermaid_render.png"):
    """Convert SVG to PNG using cairosvg."""
    import cairosvg
    cairosvg.svg2png(url=svg_path, write_to=png_path)
    size = os.path.getsize(png_path)
    print(f"  PNG: {size} bytes")
    return png_path, size

def upload_image(token, png_path, size, doc_id):
    """Upload PNG to Feishu and get file token."""
    with open(png_path, "rb") as f:
        r = requests.post(
            f"{BASE}/open-apis/drive/v1/medias/upload_all",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("diagram.png", f, "image/png")},
            data={
                "file_name": "diagram.png",
                "parent_type": "docx_image",
                "parent_node": doc_id,
                "size": str(size),
            }
        )
    result = r.json()
    if result.get("code") == 0:
        ft = result["data"]["file_token"]
        print(f"  Uploaded: token={ft}")
        return ft
    print(f"  Upload failed: {result.get('msg','')}")
    return None

def insert_image_block(token, doc_id, file_token):
    """Insert an image block into the document."""
    # Try different formats
    for fmt in [
        {"token": file_token},
        {"token": file_token, "width": 400, "height": 300},
    ]:
        r = requests.post(
            f"{BASE}/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"children": [{"block_type": 27, "image": fmt}], "index": -1}
        )
        result = r.json()
        if result.get("code") == 0:
            print(f"  Image block inserted!")
            return True
        else:
            print(f"  Format {list(fmt.keys())}: {result.get('msg','')}")
    return False

def main():
    token = get_token()
    
    # State machine diagram
    diagram = """stateDiagram-v2
    [*] --> A: Start
    A --> B: condition_met
    A --> A: not_met
    B --> [*]: done"""
    
    print("1. Rendering mermaid...")
    svg = render_mermaid_svg(diagram)
    if not svg:
        return
    
    print("2. Converting to PNG...")
    png, size = svg_to_png(svg)
    
    print("3. Uploading to Feishu...")
    ft = upload_image(token, png, size, DOC_ID)
    if not ft:
        return
    
    print("4. Inserting image block...")
    insert_image_block(token, DOC_ID, ft)

if __name__ == "__main__":
    main()
