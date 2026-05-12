#!/usr/bin/env python3
"""Delete old text drawing block from GChm."""
import requests, json

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
OLD_ID = "Fq6XdQXbVoxcgVxmv9dcTsMlngh"
BASE = "https://open.feishu.cn"

r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]

for url, desc in [
    (f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{OLD_ID}", "blocks/{id}"),
    (f"{BASE}/open-apis/docx/v1/documents/{DOC_ID}/blocks/{DOC_ID}/children/{OLD_ID}", "children/{id}"),
]:
    r = requests.delete(url, headers={"Authorization": f"Bearer {token}"})
    print(f"{desc}: {r.status_code} {r.text[:200]}")
