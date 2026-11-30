VENV   := .venv
PYTHON := $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
CONFIG := config.txt

MYPY_FLAGS := --warn-return-any --warn-unused-ignores \
	--ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

.PHONY: install run debug clean lint lint-strict test build

install:
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/python -m pip install -r requirements.txt

CONFIG := test_map.txt
# ...
run:
	$(PYTHON) src/main.py $(CONFIG)

debug:
	$(PYTHON) -m pdb src/main.py $(CONFIG)

clean:
	find . -type d \( -name __pycache__ -o -name .mypy_cache \
		-o -name .pytest_cache -o -name '*.egg-info' \) \
		-not -path './$(VENV)/*' -prune -exec rm -rf {} +
	rm -rf build dist

lint:
	$(PYTHON) -m flake8 src
	$(PYTHON) -m mypy src $(MYPY_FLAGS)

lint-strict:
	$(PYTHON) -m flake8 src
	$(PYTHON) -m mypy src --strict

test:
	$(PYTHON) -m pytest -q

build:
	rm -rf build dist flyin-*.tar.gz flyin-*.whl
	$(PYTHON) -m build
	cp dist/flyin-* .