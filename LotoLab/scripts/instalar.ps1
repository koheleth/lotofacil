# Instalação local do LotoLab (Windows PowerShell). Requer Python >= 3.11.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.lock
.\.venv\Scripts\python -m pip install --no-deps -e .
.\.venv\Scripts\python -m lotolab import
.\.venv\Scripts\python -m pytest -q -m "not slow"
Write-Host "Pronto. Interface: .\.venv\Scripts\streamlit run src\lotolab\ui\app.py"
