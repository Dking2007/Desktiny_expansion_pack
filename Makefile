# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
PYTHON ?= python3
# Path to a Desktiny checkout (used by test-desktiny).
DESKTINY_DIR ?= ..
VENV ?= .venv
# Python có sẵn SDK và công cụ (môi trường đang bật, CI) thì dùng luôn; chưa có thì tạo .venv, không đụng Python hệ thống.
READY := $(shell $(PYTHON) -c "import desktiny_plugin, pytest, ruff" >/dev/null 2>&1 && echo yes)
PY := $(if $(READY),$(PYTHON),$(VENV)/bin/python)
ENV := $(if $(READY),,$(VENV)/.xong)

.PHONY: help venv phong-chu build test test-js test-desktiny lint dist up
help:
	@echo "venv            tạo .venv, cài SDK và công cụ (các lệnh dưới tự gọi khi cần)"
	@echo "phong-chu       tải phông chữ của trang plugin vào sdk/phong-chu/ (build tự gọi)"
	@echo "build / dist    kiểm rồi đóng gói mọi gói giao diện và plugin thành .zip trong dist/ (CHON="nhan-su ky-so" để chọn, HOST=… cho máy chủ thật)"
	@echo "test            test máy chủ plugin (Python)"
	@echo "test-js         test mã trang của plugin đóng gói (Node 22)"
	@echo "test-desktiny   cài thật mọi gói và plugin vào Desktiny ở DESKTINY_DIR rồi chạy luồng"
	@echo "lint            ruff"
	@echo "up              chạy máy chủ các plugin kết nối (deploy/compose.yaml, cần deploy/.env)"

$(VENV)/.xong: requirements.txt requirements-dev.txt
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install -q -r requirements-dev.txt
	touch $@

venv: $(VENV)/.xong

phong-chu:
	$(PYTHON) scripts/phong_chu.py

test: $(ENV)
	PYTHONPATH=lib $(PY) -m pytest -q tests --ignore=tests/desktiny

test-js:
	node --test tests/js/*.test.mjs

test-desktiny: # chạy bằng Python đã cài Desktiny
	DESKTINY_DIR=$(DESKTINY_DIR) PYTHONPATH=lib $(PYTHON) -m pytest -q tests/desktiny

lint: $(ENV)
	$(PY) -m ruff check .

build dist: $(ENV)
	$(PY) scripts/dong_goi.py $(CHON) $(if $(HOST),--host $(HOST))

up: phong-chu
	docker compose -f deploy/compose.yaml --env-file deploy/.env up -d --build
