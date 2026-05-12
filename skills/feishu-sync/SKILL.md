---
name: feishu-sync
description: 将 workspace 中的所有 skills 和配置同步到 GitHub。首次使用需要配置 GitHub 仓库信息（项目名、token），之后可一键备份和恢复。使用场景：用户说"把 skills 同步到 GitHub"、"备份 workspace"、"换电脑了恢复配置"等。
---

# Workspace 同步到 GitHub

## 快速使用

```bash
# 首次：配置仓库
python3 scripts/sync.py --setup

# 推送
python3 scripts/sync.py --push

# 拉取（新电脑恢复）
python3 scripts/sync.py --pull
```

## 配置

首次运行 `--setup` 会交互式询问：
- GitHub 项目名（格式：`用户名/仓库名`）
- Personal Access Token（选填，公开仓库可不填）
- 本地 workspace 路径（默认 ~/.openclaw/workspace）

配置保存在 `~/.openclaw/sync_config.json`。

## 同步内容

默认同步：
- `skills/` — 所有 skill 文件
- `*.md` — workspace 根目录的 markdown（MEMORY.md、TOOLS.md 等）
- 排除：`memory/` 日常记录、`*.pyc`、`node_modules/`

## 恢复到新电脑

```bash
# 1. 克隆仓库
git clone <仓库URL> ~/.openclaw/workspace

# 2. 重新安装依赖
openclaw gateway restart

# 或者
python3 skills/feishu-sync/scripts/sync.py --pull
```
