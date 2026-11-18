#!/usr/bin/env bash
# 把工作流工具导出到 D:/Desktop/EarlyZ/workflow-kit（只读快照，给文档/交接用）。
# 真相在 E:/Tools/workflow-kit（git 仓）。用法：bash sync-export.sh
set -euo pipefail
SRC="E:/Tools/workflow-kit"
DST="D:/Desktop/EarlyZ/workflow-kit"
mkdir -p "$DST/tests"
cp "$SRC/wfk.py" "$SRC/README.md" "$DST/"
rm -rf "$DST/tests"; cp -r "$SRC/tests" "$DST/tests"
VER=$(cd "$SRC" && git describe --tags --always 2>/dev/null || echo unknown)
SHA=$(cd "$SRC" && git rev-parse --short HEAD 2>/dev/null || echo unknown)
printf '快照 %s (%s) 生成于 %s\n真相仓：E:\\Tools\\workflow-kit\n远端：https://github.com/baolongzhanshenNo1/EarlyZ-workflow-kit\n' \
  "$VER" "$SHA" "$(date '+%Y-%m-%d %H:%M')" > "$DST/VERSION.txt"
echo "exported $VER @$SHA"
