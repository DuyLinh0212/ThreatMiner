Set-Location "f:\NgDuyLinh\Personal_Project\ThreatMiner\backend"
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
