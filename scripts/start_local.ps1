<#
.SYNOPSIS
Start MALARIA VISION AI locally on http://127.0.0.1:8000 (Backend + built Frontend).
#>
param(
    [int]$Port = 8000,
    [switch]$DevFrontend
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$VenvUvicorn = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path -LiteralPath $VenvUvicorn)) {
    throw "Missing backend\.venv. Run .\scripts\setup_local.ps1 first."
}
if (-not (Test-Path -LiteralPath (Join-Path $BackendDir ".env"))) {
    throw "Missing backend\.env. Run .\scripts\setup_local.ps1 or copy backend\.env.example to backend\.env."
}

if ($DevFrontend) {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; npm.cmd run dev -- --host 127.0.0.1 --port 5173"
    Write-Host "Started Vite dev server at http://127.0.0.1:5173" -ForegroundColor Cyan
}

Write-Host "Starting FastAPI server at http://127.0.0.1:$Port (Swagger: http://127.0.0.1:$Port/docs)..." -ForegroundColor Green
Push-Location $BackendDir
try {
    & $VenvUvicorn main:app --host 127.0.0.1 --port $Port
} finally {
    Pop-Location
}
