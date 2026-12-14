# CutScript one-click launcher for Windows
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

# Auto-detect virtual environment or active Conda Python, fallback to PATH python
$PyExe = "python"
if ($env:CONDA_PREFIX -and (Test-Path "$env:CONDA_PREFIX\python.exe")) {
    $PyExe = "$env:CONDA_PREFIX\python.exe"
} elseif (Test-Path "$Root\backend\.venv\Scripts\python.exe") {
    $PyExe = "$Root\backend\.venv\Scripts\python.exe"
}

Write-Host "Using Python: $PyExe" -ForegroundColor DarkGray
Write-Host "Starting CutScript Backend (http://127.0.0.1:8000)..." -ForegroundColor Cyan
$Backend = Start-Process -FilePath $PyExe -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000" -WorkingDirectory "$Root\backend" -PassThru

Write-Host "Starting CutScript Frontend (http://localhost:5173)..." -ForegroundColor Green
$Frontend = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory "$Root\frontend" -PassThru

Write-Host ""
Write-Host "CutScript is running! Open http://localhost:5173 in your browser." -ForegroundColor Magenta
Write-Host "Press Ctrl+C in this window or close the spawned terminals to stop."

try {
    Wait-Process -Id $Backend.Id, $Frontend.Id
} finally {
    if (-not $Backend.HasExited) { Stop-Process -Id $Backend.Id -Force -ErrorAction SilentlyContinue }
    if (-not $Frontend.HasExited) { Stop-Process -Id $Frontend.Id -Force -ErrorAction SilentlyContinue }
}
