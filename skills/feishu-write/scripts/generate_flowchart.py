#!/usr/bin/env python3
"""
Generate high-quality flowchart PNGs for Feishu document.
Output: ~/Desktop/状态机流程图.png, ~/Desktop/fallback决策流程图.png
"""
import cairosvg, os, xml.sax.saxutils as saxutils

def esc(text):
    return saxutils.escape(text)

def gen_state_machine():
    w, h = 700, 520
    
    # States: [label, cx, cy, box_w, box_h]
    states = [
        ("LaneFollowing",   200, 70,  180, 50),
        ("LaneChanging",    200, 180, 180, 50),
        ("Cancelling",      200, 290, 180, 50),
        ("LaneChangeStuck", 200, 400, 180, 50),
        ("FallbackStuck",   480, 400, 180, 50),
    ]
    
    lines = []
    # Background
    lines.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="white"/>')
    
    # Title
    lines.append(f'<text x="{w//2}" y="35" font-family="Arial,sans-serif" font-size="20" font-weight="bold" fill="#222" text-anchor="middle">变道决策状态机</text>')
    
    # Draw state boxes
    for label, cx, cy, bw, bh in states:
        x, y = cx - bw//2, cy - bh//2
        lines.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" ry="10" fill="#E3F2FD" stroke="#1976D2" stroke-width="3"/>')
        lines.append(f'<text x="{cx}" y="{cy}" font-family="Arial,sans-serif" font-size="16" font-weight="bold" fill="#333" text-anchor="middle" dominant-baseline="central">{esc(label)}</text>')
    
    # Draw arrows with labels
    # Format: (from_idx, to_idx, mx1,my1, mx2,my2, label, ...)
    # Manual arrow routing
    arrows = [
        # 0->1: down
        (0, 1, 200,95, 200,155, "FixLaneChangeState"),
        # 1->0: right and up
        (1, 0, 290,180, 500,180, 500,95, 290,95, "变道完成"),
        # 1->2: down  
        (1, 2, 200,205, 200,265, "fallback_executed\n+ !backup_selected"),
        # 1->3: right-down
        (1, 3, 200,205, 200,220, 400,220, 400,400, ""),
        # 2->0: right-up
        (2, 0, 290,290, 500,290, 500,95, 290,95, "回退完成"),
        # 2->4: right-level
        (2, 4, 290,290, 480,375, "静止>90s"),
        # 3->0: right then up-left
        (3, 0, 290,400, 500,400, 500,95, 290,95, "继续完成"),
        # 4->0: left then up
        (4, 0, 390,400, 100,400, 100,95, 290,95, "继续完成"),
    ]
    
    for arrow_data in arrows:
        fi = arrow_data[0]
        ti = arrow_data[1]
        label = arrow_data[-1]
        points = arrow_data[2:-1]
        
        # Build path from points
        path_d = f"M {points[0]},{points[1]}"
        for i in range(2, len(points), 2):
            path_d += f" L {points[i]},{points[i+1]}"
        
        fx, fy = points[-2], points[-1]
        
        lines.append(f'<path d="{path_d}" stroke="#555" stroke-width="2" fill="none"/>')
        lines.append(f'<polygon points="{fx-6},{fy-5} {fx-6},{fy+5} {fx},{fy}" fill="#555"/>')
        
        if label:
            # Find mid-point of the visible segment (skip the first entry into the box)
            mid_idx = len(points) // 4 * 2
            if mid_idx >= len(points):
                mid_idx = len(points) - 2
            lx, ly = points[mid_idx], points[mid_idx+1]
            
            # Background for label
            lines.append(f'<rect x="{lx-80}" y="{ly-20}" width="160" height="30" rx="4" fill="white" stroke="#CCC" stroke-width="1"/>')
            
            for i, line in enumerate(label.split("\n")):
                lines.append(f'<text x="{lx}" y="{ly-3+i*14}" font-family="Arial,sans-serif" font-size="11" fill="#444" text-anchor="middle">{esc(line)}</text>')
    
    # Special: add "静止>90s" label for 1->3
    lines.append(f'<text x="300" y="310" font-family="Arial,sans-serif" font-size="11" fill="#444" text-anchor="middle">静止>90s</text>')
    # Special: "静止>90s" for 2->4
    lines.append(f'<rect x="310" y="285" width="120" height="20" rx="4" fill="white" stroke="#CCC" stroke-width="1"/>')
    lines.append(f'<text x="370" y="298" font-family="Arial,sans-serif" font-size="11" fill="#444" text-anchor="middle">静止>90s</text>')
    
    # Stuck state labels
    lines.append(f'<rect x="310" y="395" width="120" height="20" rx="4" fill="white" stroke="#CCC" stroke-width="1"/>')
    lines.append(f'<text x="370" y="408" font-family="Arial,sans-serif" font-size="11" fill="#444" text-anchor="middle">已超过90s</text>')
    lines.append(f'<rect x="100" y="395" width="120" height="20" rx="4" fill="white" stroke="#CCC" stroke-width="1"/>')
    lines.append(f'<text x="160" y="408" font-family="Arial,sans-serif" font-size="11" fill="#444" text-anchor="middle">已超过90s</text>')
    
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">' + "".join(lines) + "</svg>"

def gen_fallback():
    w, h = 700, 520
    
    lines = []
    lines.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="white"/>')
    lines.append(f'<text x="{w//2}" y="35" font-family="Arial,sans-serif" font-size="20" font-weight="bold" fill="#222" text-anchor="middle">Fallback 决策链</text>')
    
    # Node definitions: (label_lines, cx, cy, type)
    # type: "box" or "diamond"
    nodes = [
        (["LaneChanging", "执行中"], 350, 80, "box"),
        (["跨 RTGC", "车道?"], 350, 170, "diamond"),
        (["检测到", "碰撞风险?"], 350, 270, "diamond"),
        (["停车等待", "静5.0s 动3.5s"], 100, 360, "box"),
        (["有空间", "缩Margin到8m"], 350, 360, "box"),
        (["无空间+慢速", "FallbackManeuver"], 550, 360, "box"),
    ]
    
    # Draw nodes
    for label_lines, cx, cy, ntype in nodes:
        if ntype == "diamond":
            size = 90
            pts = f"{cx},{cy-size//2} {cx+size//2},{cy} {cx},{cy+size//2} {cx-size//2},{cy}"
            lines.append(f'<polygon points="{pts}" fill="#FFF9C4" stroke="#F9A825" stroke-width="3"/>')
        else:
            bw, bh = 150, 50
            x, y = cx - bw//2, cy - bh//2
            lines.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" ry="10" fill="#E3F2FD" stroke="#1976D2" stroke-width="3"/>')
        
        for i, line in enumerate(label_lines):
            ly = cy - 7 + i * 16
            lines.append(f'<text x="{cx}" y="{ly}" font-family="Arial,sans-serif" font-size="14" fill="#333" text-anchor="middle" dominant-baseline="central">{esc(line)}</text>')
    
    # Arrows
    arrow_defs = [
        (350, 105, 350, 135, ""),
        (350, 195, 350, 235, ""),
        (350, 295, 110, 335, "有碰撞"),
        (350, 295, 350, 335, ""),
        (350, 295, 550, 335, ""),
        (110, 385, 110, 410, ""),
        (350, 385, 350, 410, ""),
        (550, 385, 550, 410, ""),
    ]
    
    for x1, y1, x2, y2, label in arrow_defs:
        lines.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="#555" stroke-width="2" fill="none"/>')
        if x2 > x1:
            lines.append(f'<polygon points="{x2-6},{y2-5} {x2-6},{y2+5} {x2},{y2}" fill="#555"/>')
        elif y2 > y1:
            lines.append(f'<polygon points="{x2-5},{y2-6} {x2+5},{y2-6} {x2},{y2}" fill="#555"/>')
        elif y2 < y1:
            lines.append(f'<polygon points="{x2-5},{y2+6} {x2+5},{y2+6} {x2},{y2}" fill="#555"/>')
        else:
            lines.append(f'<polygon points="{x2-6},{y2-5} {x2-6},{y2+5} {x2},{y2}" fill="#555"/>')
        
        if label:
            lines.append(f'<text x="{(x1+x2)//2}" y="{(y1+y2)//2-5}" font-family="Arial,sans-serif" font-size="12" fill="#D32F2F" text-anchor="middle">{esc(label)}</text>')
    
    # Labels on arrows
    lines.append(f'<text x="360" y="185" font-family="Arial,sans-serif" font-size="12" fill="#555" text-anchor="start">否→跳过</text>')
    lines.append(f'<text x="360" y="285" font-family="Arial,sans-serif" font-size="12" fill="#555" text-anchor="start">否→无操作</text>')
    
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">' + "".join(lines) + "</svg>"

def main():
    desk = os.path.expanduser("~/Desktop")
    os.makedirs(desk, exist_ok=True)
    
    sm_svg = gen_state_machine()
    sm_png = os.path.join(desk, "状态机流程图.png")
    cairosvg.svg2png(bytestring=sm_svg.encode(), write_to=sm_png)
    print(f"状态机流程图: {sm_png} ({os.path.getsize(sm_png)} bytes)")
    
    fb_svg = gen_fallback()
    fb_png = os.path.join(desk, "fallback决策流程图.png")
    cairosvg.svg2png(bytestring=fb_svg.encode(), write_to=fb_png)
    print(f"Fallback决策图: {fb_png} ({os.path.getsize(fb_png)} bytes)")
    
    print("\n打开飞书文档，拖入图片即可。")

if __name__ == "__main__":
    main()
