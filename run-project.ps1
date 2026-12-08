# NyayaSetu - Launch Script
$projectRoot = "C:\Users\khare\OneDrive\Desktop\Legal Helper"
$frontendPath = Join-Path $projectRoot "frontend"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   Starting NyayaSetu Legal Assistant...   " -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Start Backend in a new window
Write-Host "[1/2] Starting Backend Server (FastAPI on http://127.0.0.1:8001)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$projectRoot'; if (Test-Path '.\.venv\Scripts\Activate.ps1') { . '.\.venv\Scripts\Activate.ps1' } else { . '.\venv\Scripts\Activate.ps1' }; `$env:OPENBLAS_NUM_THREADS='1'; Write-Host 'NyayaSetu Backend Running on http://127.0.0.1:8001' -ForegroundColor Cyan; uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload"

Start-Sleep -Seconds 2

# 2. Start Frontend in a new window
Write-Host "[2/2] Starting Frontend App (React Vite on http://localhost:5173)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$frontendPath'; Write-Host 'NyayaSetu Frontend Running on http://localhost:5173' -ForegroundColor Cyan; npm run dev"

Start-Sleep -Seconds 3

# 3. Open browser
Start-Process "http://localhost:5173"

Write-Host "`nBoth Backend and Frontend started successfully in their own windows!" -ForegroundColor Green
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Yellow
Write-Host "Backend API: http://127.0.0.1:8001/docs" -ForegroundColor Yellow
