# One-time setup on a new Windows laptop. Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_local.ps1
# Needs Python 3.11 and Ollama (https://ollama.com/download) installed first.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

function Invoke-Step($label, [scriptblock]$command) {
    Write-Host "`n==> $label" -ForegroundColor Cyan
    & $command
    if ($LASTEXITCODE -ne 0) { throw "Step failed: $label" }
}

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    throw "Ollama is not installed. Install it from https://ollama.com/download, then run this script again."
}

if (-not (Test-Path .venv\Scripts\python.exe)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        Invoke-Step "Creating virtual environment (Python 3.11)" { py -3.11 -m venv .venv }
    } else {
        Invoke-Step "Creating virtual environment" { python -m venv .venv }
    }
}
$python = ".\.venv\Scripts\python.exe"

Invoke-Step "Upgrading pip" { & $python -m pip install --upgrade pip }
Invoke-Step "Installing Python packages" { & $python -m pip install -r requirements-local.txt }
Invoke-Step "Downloading the chat model" { ollama pull qwen2.5:3b-instruct }
Invoke-Step "Downloading the vision model" { ollama pull qwen2.5vl:3b }

# The API locks the local Qdrant folder, so stop it before rebuilding the knowledge base.
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
Invoke-Step "Building the knowledge base from DATA_CLASSROOM" { & $python -m app.ingestion.processor DATA_CLASSROOM --wipe }

Write-Host "`nSetup complete. Start the app with: powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1" -ForegroundColor Green
