# Starts the API (port 8000) in a new window and the chat UI (port 8501) here.
#   powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1
# Run scripts\setup_local.ps1 once before the first start.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $python)) { throw "Run scripts\setup_local.ps1 first." }
if (-not (Test-Path qdrant_local)) { throw "Knowledge base missing. Run scripts\setup_local.ps1 first." }

Get-NetTCPConnection -LocalPort 8000, 8501 -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }

Start-Process -FilePath $python -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"
Write-Host "API starting on http://127.0.0.1:8000 (separate window)."

Start-Sleep -Seconds 5
Write-Host "Chat UI starting on http://localhost:8501"
& $python -m streamlit run ui/app.py --server.port 8501
