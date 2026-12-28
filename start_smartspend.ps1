$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "apps\web"

if (-not (Test-Path (Join-Path $Backend ".env"))) {
    Write-Host "Missing backend\.env. Copy backend\.env.example to backend\.env and configure Supabase values." -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path (Join-Path $Frontend ".env.local")) -and -not (Test-Path (Join-Path $Frontend ".env"))) {
    Write-Host "Missing apps\web\.env or apps\web\.env.local. Vite loads either file automatically." -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path (Join-Path $Backend ".venv\Scripts\python.exe"))) {
    Write-Host "Backend virtual environment not found. Create it and install backend\requirements.txt first." -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Write-Host "Frontend dependencies not found. Run npm ci inside apps\web first." -ForegroundColor Yellow
    exit 1
}

$BackendCommand = "Set-Location -LiteralPath '$Backend'; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
$FrontendCommand = "Set-Location -LiteralPath '$Frontend'; npm run dev -- --host 0.0.0.0"

Start-Process powershell.exe -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $BackendCommand)
Start-Process powershell.exe -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $FrontendCommand)

Start-Sleep -Seconds 4
$BraveCandidates = @(
    (Get-Command brave.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
    "$env:ProgramFiles\BraveSoftware\Brave-Browser\Application\brave.exe",
    "$env:LOCALAPPDATA\BraveSoftware\Brave-Browser\Application\brave.exe"
) | Where-Object { $_ -and (Test-Path $_) }

if ($BraveCandidates.Count -gt 0) {
    Start-Process -FilePath $BraveCandidates[0] -ArgumentList "http://localhost:5173"
} else {
    Start-Process "http://localhost:5173"
}
$ActiveConfig = Get-NetIPConfiguration -ErrorAction SilentlyContinue | Where-Object { $_.NetAdapter.Status -eq "Up" -and $_.IPv4DefaultGateway -ne $null } | Select-Object -First 1
$WifiAddress = $ActiveConfig.IPv4Address.IPAddress
Write-Host "SmartSpend startup requested." -ForegroundColor Green
Write-Host "Web: http://localhost:5173 | API: http://localhost:8000/health"
if ($WifiAddress) { Write-Host "Phone API address (same Wi-Fi): http://${WifiAddress}:8000" -ForegroundColor Cyan }
Write-Host "Keep both terminal windows open. If the phone cannot reach the API, allow TCP port 8000 through Windows Firewall on Private networks."
