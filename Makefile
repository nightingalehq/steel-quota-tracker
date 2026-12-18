.PHONY: check test lint pbip data collect
PY ?= .venv/bin/python

check: lint test pbip data   ## everything CI runs

lint:
	$(PY) -m ruff check .

test:
	$(PY) -m pytest -q

pbip:
	$(PY) tools/check_pbip.py .

data:
	$(PY) -m collect.check_data data

collect:
	$(PY) -m collect.collect
