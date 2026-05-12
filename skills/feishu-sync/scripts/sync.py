#!/usr/bin/env python3
"""
Sync OpenClaw workspace with GitHub.
Usage:
  python3 sync.py --setup     # First-time config
  python3 sync.py --push      # Push workspace to GitHub
  python3 sync.py --pull      # Pull from GitHub (restore)
"""
import json, os, subprocess, sys, argparse
from pathlib import Path

CONFIG_PATH = os.path.expanduser("~/.openclaw/sync_config.json")
DEFAULT_WORKSPACE = os.path.expanduser("~/.openclaw/workspace")

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH) as f:
            return json.load(f)
    return {}

def save_config(config):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)
    print(f"配置已保存: {CONFIG_PATH}")

def run_cmd(cmd, cwd=None):
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    return result.returncode, result.stdout.strip(), result.stderr.strip()

def setup():
    print("=== GitHub 同步配置 ===\n")
    
    config = load_config()
    
    repo = input(f"GitHub 项目名 (格式: 用户名/仓库名) [{config.get('repo','')}]: ").strip()
    if repo:
        config["repo"] = repo
    elif not config.get("repo"):
        print("❌ 必须输入项目名")
        return
    
    token = input(f"Personal Access Token (选填，公开仓库可不填): ").strip()
    if token:
        config["token"] = token
    
    workspace = input(f"Workspace 路径 [{config.get('workspace', DEFAULT_WORKSPACE)}]: ").strip()
    if workspace:
        config["workspace"] = workspace
    elif not config.get("workspace"):
        config["workspace"] = DEFAULT_WORKSPACE
    
    save_config(config)
    print("\n✅ 配置完成！运行 --push 推送。")

def push():
    config = load_config()
    if not config.get("repo"):
        print("❌ 未配置 GitHub 项目。先运行 --setup")
        return
    
    ws = config["workspace"]
    repo = config["repo"]
    token = config.get("token", "")
    
    # Check if .git exists
    git_dir = os.path.join(ws, ".git")
    if not os.path.exists(git_dir):
        print(f"初始化 Git 仓库: {ws}")
        run_cmd("git init", ws)
        
        # Set remote
        if token:
            remote_url = f"https://{token}@github.com/{repo}.git"
        else:
            remote_url = f"https://github.com/{repo}.git"
        
        code, out, err = run_cmd(f"git remote add origin {remote_url}", ws)
        if code != 0:
            print(f"添加远程仓库失败: {err}")
            return
        print(f"远程仓库已添加: {repo}")
    
    # Create .gitignore
    gitignore = os.path.join(ws, ".gitignore")
    if not os.path.exists(gitignore):
        with open(gitignore, "w") as f:
            f.write("""# 工作区状态
.openclaw/

# 日常记录
memory/

# Python
*.pyc
__pycache__/

# 环境配置
.env
.venv/
.*.swp

# 临时测试文件
*test_*.py
*debug_*.py
temp/

# 生成的文件
*.png
*.svg
*.jpg
feishu_doc.md
""")
        print(".gitignore 已创建")
    
    # Stage and commit
    run_cmd("git add skills/ *.md *.py *.json *.yml 2>/dev/null", ws)
    
    code, out, err = run_cmd("git status --porcelain", ws)
    if not out:
        print("没有需要提交的变更")
        return
    
    run_cmd('git commit -m "auto sync workspace"', ws)
    
    # Push
    if token:
        remote_url = f"https://{token}@github.com/{repo}.git"
        code, out, err = run_cmd(f"git push -u origin main", ws)
        if code != 0:
            code, out, err = run_cmd(f"git push -u origin master", ws)
    else:
        code, out, err = run_cmd("git push -u origin main", ws)
        if code != 0:
            code, out, err = run_cmd("git push -u origin master", ws)
    
    if code == 0:
        print(f"✅ 同步成功！已推送到 github.com/{repo}")
    else:
        print(f"⚠️ 推送失败: {err}")
        print("提示：如果是首次推送，可能需要：")
        print("  1. 先在 GitHub 上创建仓库")
        print("  2. 使用 token 认证 (运行 --setup 配置)")

def pull():
    config = load_config()
    if not config.get("repo"):
        print("❌ 未配置 GitHub 项目。先运行 --setup")
        return
    
    ws = config["workspace"]
    repo = config["repo"]
    token = config.get("token", "")
    
    if token:
        remote_url = f"https://{token}@github.com/{repo}.git"
    else:
        remote_url = f"https://github.com/{repo}.git"
    
    if os.path.exists(os.path.join(ws, ".git")):
        code, out, err = run_cmd("git pull", ws)
    else:
        code, out, err = run_cmd(f"git clone {remote_url} {ws}", os.path.dirname(ws))
    
    if code == 0:
        print(f"✅ 拉取成功！")
    else:
        print(f"❌ 拉取失败: {err}")

def main():
    parser = argparse.ArgumentParser(description="同步 OpenClaw workspace 到 GitHub")
    parser.add_argument("--setup", action="store_true", help="首次配置")
    parser.add_argument("--push", action="store_true", help="推送到 GitHub")
    parser.add_argument("--pull", action="store_true", help="从 GitHub 拉取")
    
    args = parser.parse_args()
    
    if args.setup:
        setup()
    elif args.push:
        push()
    elif args.pull:
        pull()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
