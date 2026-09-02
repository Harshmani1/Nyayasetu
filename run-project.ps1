$projectRoot = "C:\Users\khare\OneDrive\Desktop\Legal Helper"
$backendPath = Join-Path $projectRoot "backend"
$frontendPath = Join-Path $projectRoot "frontend"

Write-Host "Starting Legal Helper backend and frontend..." -ForegroundColor Cyan

# Activate venv if it exists
if (Test-Path (Join-Path $projectRoot "venv\Scripts\Activate.ps1")) {
    . (Join-Path $projectRoot "venv\Scripts\Activate.ps1")
} else {
    Write-Host "Virtual environment not found. Creating one..." -ForegroundColor Yellow
    py -m venv "$projectRoot\venv"
    . (Join-Path $projectRoot "venv\Scripts\Activate.ps1")
}

# Install dependencies if needed
Set-Location $projectRoot
python -m pip install -r requirements.txt

# Start backend in a new PowerShell window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$projectRoot'; .\venv\Scripts\Activate.ps1; python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001"

# Start frontend in a new PowerShell window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$frontendPath'; npm install; npm run dev -- --host 0.0.0.0"

Write-Host "Backend and frontend have been started in separate windows." -ForegroundColor Green
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Green
Write-Host "Backend: http://127.0.0.1:8001/docs" -ForegroundColor Green
