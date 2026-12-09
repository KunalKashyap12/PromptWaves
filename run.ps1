$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
python -m pytest -q
python export_outputs.py
python -m uvicorn app:app --host 127.0.0.1 --port 8000
