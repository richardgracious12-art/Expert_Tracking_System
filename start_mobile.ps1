$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Mobile = Join-Path $Root 'apps\mobile'

if (-not (Test-Path (Join-Path $Mobile 'package.json'))) { throw "Cannot find apps\mobile\package.json. Extract the complete project and run this script from the project root." }
if (-not (Test-Path (Join-Path $Mobile '.env'))) { throw "apps\mobile\.env is missing. Create it from .env.example and add your existing Supabase settings. This script will not edit it." }
if (-not (Test-Path (Join-Path $Mobile 'package-lock.json'))) { throw "apps\mobile\package-lock.json is missing. Do not run npm ci; run npm install inside apps\mobile to create a lockfile, then retry." }

Write-Host ''
Write-Host 'SmartSpend AI - Android development launcher' -ForegroundColor Cyan
Write-Host '1. LAN (recommended when phone and laptop share an unrestricted Wi-Fi network)' 
Write-Host '2. Tunnel (use when Expo QR/LAN connection is blocked by the Wi-Fi/router)'
$Mode = Read-Host 'Choose 1 or 2'
if ($Mode -notin @('1','2')) { throw 'Choose 1 for LAN or 2 for Tunnel.' }

$Wifi = Get-NetIPConfiguration -ErrorAction SilentlyContinue |
  Where-Object { $_.NetAdapter.Status -eq 'Up' -and $_.NetAdapter.InterfaceDescription -match 'Wi-Fi|Wireless' -and $_.IPv4DefaultGateway } |
  Select-Object -First 1
if (-not $Wifi) {
  $Wifi = Get-NetIPConfiguration -ErrorAction SilentlyContinue |
    Where-Object { $_.NetAdapter.Status -eq 'Up' -and $_.IPv4DefaultGateway } |
    Select-Object -First 1
}
$Ip = $null
if ($Wifi -and $Wifi.IPv4Address) { $Ip = $Wifi.IPv4Address[0].IPAddress }
if (-not $Ip) { throw 'Could not detect the laptop IPv4 address. Run ipconfig and set EXPO_PUBLIC_API_URL in apps\mobile\.env to http://<laptop-wifi-ip>:8000.' }

# Override only this PowerShell process. The user's .env file remains untouched.
$env:EXPO_PUBLIC_API_URL = "http://${Ip}:8000"
Set-Location -LiteralPath $Mobile

if (-not (Test-Path (Join-Path $Mobile 'node_modules\expo\package.json'))) {
  Write-Host 'Mobile dependencies are not installed. Installing from package-lock.json...' -ForegroundColor Yellow
  npm ci
  if ($LASTEXITCODE -ne 0) { throw 'npm ci failed. Copy the complete error output before trying another install command.' }
}

Write-Host "Mobile API URL for this session: $env:EXPO_PUBLIC_API_URL" -ForegroundColor Green
Write-Host 'Before scanning, ensure FastAPI is running with --host 0.0.0.0 --port 8000.' -ForegroundColor Yellow
if ($Mode -eq '1') {
  Write-Host 'Starting Expo in LAN mode...' -ForegroundColor Green
  npx expo start --lan --clear
} else {
  Write-Host 'Starting Expo in tunnel mode. First tunnel startup may take longer...' -ForegroundColor Green
  npx expo start --tunnel --clear
}
