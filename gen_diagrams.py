#!/usr/bin/env python3
"""Generate mermaid diagrams as images and upload to Feishu."""
import subprocess, json, requests, time, os, base64

APP_ID = "cli_a976971cfa3d5bc4"
APP_SECRET = "ajPRe8c3SO5reuQSfzlcrGwwsx5uqJkF"
DOC_ID = "GChmw0a90izl5Kke2ZxcXxCFnic"
BASE = "https://open.feishu.cn"

diagrams = {
    "state_machine": """stateDiagram-v2
    [*] --> LaneFollowing
    LaneFollowing --> LaneChanging: FixLaneChangeState
    LaneChanging --> LaneFollowing: Complete
    LaneChanging --> Cancelling: fallback_executed
    LaneChanging --> LaneChangeStuck: stuck > 90s
    Cancelling --> LaneFollowing: Returned
    Cancelling --> FallbackStuck: stuck > 90s
    LaneChangeStuck --> LaneFollowing: Complete
    FallbackStuck --> LaneFollowing: Returned""",

    "fallback_decision": """flowchart TD
    LC[LaneChanging] --> RTGC{Crossing RTGC?}
    RTGC -->|No| Skip[Skip Fallback]
    RTGC -->|Yes| FB[FallbackDecider]
    FB --> Collision{Collision?}
    Collision -->|No| NoOp[No Action]
    Collision -->|Yes| Stop[Stop & Wait]
    Stop -->|5.0s Static / 3.5s Dynamic| Confirm{Environment Confirmed}
    Confirm -->|Still < 8.0m| Fallback[FallbackManeuver]
    Confirm -->|> 8.0m Space| Shrink[Shrink Safety Margin]
    Fallback -->|Missed Last Point| Shrink""",

    "call_chain": """flowchart LR
    subgraph Solve[ManeuverPlanner::Solve]
        A[Task/Scene Check] --> B[ObjectLevelDecision]
    end
    B --> C{DeciderFactory::RunFactory}
    C --> D[EmergentBrake]
    C --> E[RouteGraph Check]
    C --> F[Occupancy Scope]
    C --> G[FormulateOccupancies]
    G --> H[LaneChangeDecider]
    G --> I[IntersectionDecider]
    G --> J[OvertakeRequester]
    H & I & J --> K[MergeDeciderResults]"""
}

# Get Feishu token
r = requests.post(f"{BASE}/open-apis/auth/v3/tenant_access_token/internal",
                  json={"app_id": APP_ID, "app_secret": APP_SECRET})
token = r.json()["tenant_access_token"]
print("Token OK")

os.makedirs("/tmp/diagrams", exist_ok=True)

for name, mermaid_code in diagrams.items():
    # Create HTML with mermaid
    html = f"""<html><body style="background:white;margin:20px">
    <pre class="mermaid" style="font-size:11px">
    {mermaid_code}
    </pre>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <script>mermaid.initialize({{startOnLoad:true,theme:'default',securityLevel:'loose'}});</script>
    </body></html>"""
    
    html_path = f"/tmp/diagrams/{name}.html"
    png_path = f"/tmp/diagrams/{name}.png"
    
    with open(html_path, "w") as f:
        f.write(html)
    
    # Use playwright to render
    result = subprocess.run(
        ["npx", "playwright", "screenshot", 
         "--viewport-size", "1200,800",
         f"file://{html_path}", png_path],
        capture_output=True, text=True, timeout=30
    )
    
    if os.path.exists(png_path) and os.path.getsize(png_path) > 100:
        print(f"  {name}: {os.path.getsize(png_path)} bytes")
    else:
        print(f"  {name}: FAILED - {result.stderr[:200]}")

print("\nDone generating diagrams")
