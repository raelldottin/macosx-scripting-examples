PYTHON ?= python3

venv:
	$(PYTHON) -m venv .venv
	. .venv/bin/activate && python -m pip install -e .

test-unit:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests/unit -t .

test-integration:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests/integration -t .

test: test-unit test-integration

compile:
	PYTHONPATH=src $(PYTHON) -m compileall -q scripts src tests
