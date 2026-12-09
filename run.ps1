$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
npm --prefix frontend install
python -m pytest -q tests/test_phase0.py tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py
python export_outputs.py
Start-Process -NoNewWindow python -ArgumentList "-m uvicorn backend.app:app --host 127.0.0.1 --port 8000"
npm --prefix frontend run dev
