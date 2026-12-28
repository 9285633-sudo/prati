#!/bin/sh
# Builds the website (root folder) and the Windows edition (windows/) from src/budget.html
set -e
cd "$(dirname "$0")"
mkdir -p windows/Budget/app
python3 src/build_windows.py
python3 src/build_site.py
python3 src/build_cloud.py
