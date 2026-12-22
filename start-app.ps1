$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
function Test-ListeningPort([int]$Port) { return [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue) }
if (-not (Test-Path (Join-Path $Root ".venv\Scripts\python.exe"))) { throw "Python environment is missing. Run: python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements-core.txt" }
if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) { throw "Frontend packages are missing. Run: Set-Location frontend; npm install" }
if (-not (Test-ListeningPort 8000)) {
  $backendCommand = @'
& '.\.venv\Scripts\python.exe' backend\manage.py migrate
& '.\.venv\Scripts\python.exe' backend\manage.py runserver 0.0.0.0:8000
'@
  Start-Process powershell.exe -WorkingDirectory $Root -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $backendCommand
  Write-Host "Starting Django API on http://127.0.0.1:8000 ..."
} else { Write-Host "A service is already listening on port 8000. Verify it is the Django API." }
if (-not (Test-ListeningPort 5173)) {
  $frontendDirectory = Join-Path $Root "frontend"
  Start-Process powershell.exe -WorkingDirectory $frontendDirectory -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", "npm run dev -- --host 0.0.0.0"
  Write-Host "Starting frontend on http://localhost:5173 ..."
} else { Write-Host "Frontend is already running on port 5173." }
$ready = $false
for ($attempt = 0; $attempt -lt 45; $attempt++) {
  try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2
    $page = Invoke-WebRequest -Uri "http://localhost:5173" -UseBasicParsing -TimeoutSec 2
    if ($health.status -eq "ok" -and $page.StatusCode -eq 200) { $ready = $true; break }
  } catch { Start-Sleep -Seconds 1 }
}
if (-not $ready) { throw "RoadSense did not become ready. Check the Django and frontend terminal windows." }
Write-Host "RoadSense Django dashboard is ready. Login is not required for the classroom demo."
Write-Host "Dashboard: http://localhost:5173"
Start-Process "http://localhost:5173"
