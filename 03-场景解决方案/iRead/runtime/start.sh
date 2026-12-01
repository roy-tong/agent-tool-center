#!/bin/bash
# we-mp-rss 本地启动脚本（不依赖 Docker）
cd "$(dirname "$0")/we-mp-rss" || exit 1
export HEADLESS=true
exec ../venv/bin/python main.py
