#!/usr/bin/env bash
# 把 build.py 的产物发布到服务器。
#
#   bash deploy/deploy.sh <user@host> [远程目录]
#
# 默认远程目录 /var/www/prompt.guanjihuan.com，与 deploy/nginx.conf 里的 root 一致。
set -euo pipefail

TARGET="${1:-}"
REMOTE_DIR="${2:-/var/www/prompt.guanjihuan.com}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# 服务器上多半只有 python3（Debian/Ubuntu 不带 python 这个名字），
# 本机也可能是 python3：两个都试一遍。
PYTHON=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then PYTHON="$candidate"; break; fi
done
if [ -z "$PYTHON" ]; then
  echo "找不到 python3 或 python，装一个再发（Debian/Ubuntu：sudo apt install python3）" >&2
  exit 2
fi

if [ -z "$TARGET" ]; then
  echo "用法：bash deploy/deploy.sh <user@host> [远程目录]" >&2
  exit 2
fi

echo "[deploy] 本地构建…"
"$PYTHON" "$ROOT/build.py"

echo "[deploy] 上传到 $TARGET:$REMOTE_DIR …"
# 目标目录多半是用 sudo 建的（属主是 root），普通 ssh 用户写不进去。
# 有免密 sudo 就把属主换成当前用户；没有就让下面那句 rsync 报错，
# 并在报错时给出该敲的命令。
ssh "$TARGET" "mkdir -p '$REMOTE_DIR' && sudo -n chown \$(id -u):\$(id -g) '$REMOTE_DIR' 2>/dev/null || true"
if ! rsync -av --delete "$ROOT/dist/" "$TARGET:$REMOTE_DIR/"; then
  echo "[deploy] 上传失败：多半是 $REMOTE_DIR 的属主不是 $TARGET 这个用户。" >&2
  echo "[deploy] 在服务器上执行一次：sudo chown -R \$(id -u):\$(id -g) $REMOTE_DIR" >&2
  exit 1
fi

echo "[deploy] 远端校验…"
# 三档语言各一份页面，缺一档就是半拉子站点（英文档与中英对照档整片打不开），
# 所以三份都要验，不能只看根目录那份。
ssh "$TARGET" "ls -la '$REMOTE_DIR' && \
  test -f '$REMOTE_DIR/index.html' && \
  test -f '$REMOTE_DIR/404.html' && \
  test -f '$REMOTE_DIR/en/index.html' && \
  test -f '$REMOTE_DIR/zh-en/index.html' && \
  test -f '$REMOTE_DIR/assets/app.js' && \
  test -f '$REMOTE_DIR/assets/style.css' && \
  test -f '$REMOTE_DIR/assets/og.png' && \
  test -f '$REMOTE_DIR/en/og.png' && \
  test -f '$REMOTE_DIR/sitemap.xml' && \
  test -f '$REMOTE_DIR/robots.txt'"

echo "[deploy] 完成：https://prompt.guanjihuan.com/"
