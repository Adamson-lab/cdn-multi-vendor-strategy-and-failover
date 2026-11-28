$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "$PWD\src"
python -m cdnctl.cli validate
python -m cdnctl.cli compile
python scripts\doctor.py
python -m unittest discover -s tests -p "test_*.py" -v
