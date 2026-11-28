SHELL := /bin/bash

.PHONY: validate compile test doctor evidence polyglot clean

validate:
	PYTHONPATH=src python3 -m cdnctl.cli validate

compile:
	PYTHONPATH=src python3 -m cdnctl.cli compile

test:
	python3 -m unittest discover -s tests -p "test_*.py" -v

doctor:
	python3 scripts/doctor.py

evidence:
	python3 scripts/collect_evidence.py

polyglot:
	bash scripts/run_polyglot_checks.sh

clean:
	rm -rf .venv dist build __pycache__
