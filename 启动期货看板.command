#!/bin/zsh
cd "${0:A:h}" || exit 1

if command -v python3 >/dev/null 2>&1; then
  python3 launcher.py
elif command -v python >/dev/null 2>&1; then
  python launcher.py
else
  echo "未找到 Python 3。请先从 https://www.python.org/downloads/ 安装。"
  read "?按回车键关闭窗口..."
  exit 1
fi
