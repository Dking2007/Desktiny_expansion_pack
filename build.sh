#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
# Đóng gói mọi gói giao diện và plugin thành .zip trong dist/:  ./build.sh [--host plugins.co-quan.vn]
set -e
cd "$(dirname "$0")"
# Chưa có SDK thì tạo .venv bằng `make venv`, không cài vào Python hệ thống.
PY=$(command -v python3 || command -v python)
if ! "$PY" -c "import desktiny_plugin" 2>/dev/null; then
  make venv PYTHON="$PY"
  PY=.venv/bin/python
fi
exec "$PY" scripts/dong_goi.py "$@"
