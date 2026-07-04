param(
    [Parameter(Mandatory = $true)]
    [string]$ServerIp,

    [string]$SshUser = "ubuntu",

    [string]$SshKey = "",

    [ValidateSet("http", "https")]
    [string]$Mode = "http"
)

$ErrorActionPreference = "Stop"

$BackendRoot = Split-Path $PSScriptRoot -Parent
$RemoteDir = "kis-kis-backend"
$ComposeFile = if ($Mode -eq "https") { "docker-compose.prod.yml" } else { "docker-compose.prod.http.yml" }

Write-Host "Kis-Kis deploy -> ${SshUser}@${ServerIp}" -ForegroundColor Cyan
Write-Host "Mode: $Mode | Compose: $ComposeFile" -ForegroundColor Cyan

if (-not (Test-Path (Join-Path $BackendRoot ".env"))) {
    Write-Error ".env not found in $BackendRoot. Create it from .env.example first."
}

$sshArgs = @()
$scpArgs = @()
if ($SshKey -ne "") {
    $sshArgs += @("-i", $SshKey)
    $scpArgs += @("-i", $SshKey)
}

$target = "${SshUser}@${ServerIp}"

Write-Host "`n[1/4] Testing SSH connection..." -ForegroundColor Yellow
ssh @sshArgs -o StrictHostKeyChecking=accept-new $target "echo OK"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Cannot connect via SSH. Check IP, user, and security group (port 22)."
}

Write-Host "`n[2/4] Bootstrapping server (Docker)..." -ForegroundColor Yellow
$bootstrap = Get-Content (Join-Path $PSScriptRoot "server-bootstrap.sh") -Raw
$bootstrap = $bootstrap -replace "`r`n", "`n"
$bootstrap | ssh @sshArgs $target "bash -s"

Write-Host "`n[3/4] Uploading backend files..." -ForegroundColor Yellow
ssh @sshArgs $target "rm -rf ~/$RemoteDir && mkdir -p ~/$RemoteDir"

$exclude = @(".git", "__pycache__", ".pytest_cache", "build", ".venv", "htmlcov")
$items = Get-ChildItem $BackendRoot -Force | Where-Object {
    $_.Name -notin $exclude
}

# Create temp archive for faster upload
$archive = Join-Path $env:TEMP "kis-kis-backend-deploy.tar"
if (Test-Path $archive) { Remove-Item $archive -Force }

Push-Location $BackendRoot
try {
    tar -cf $archive `
        --exclude=.git `
        --exclude=__pycache__ `
        --exclude=.pytest_cache `
        --exclude=.venv `
        .
} finally {
    Pop-Location
}

scp @scpArgs $archive "${target}:~/${RemoteDir}.tar"
ssh @sshArgs $target "cd ~/$RemoteDir && tar -xf ../${RemoteDir}.tar && rm ../${RemoteDir}.tar"

Write-Host "`n[4/4] Starting containers..." -ForegroundColor Yellow
$deployScript = Get-Content (Join-Path $PSScriptRoot "server-deploy.sh") -Raw
$deployScript = $deployScript -replace "`r`n", "`n"
$deployScript | ssh @sshArgs $target "COMPOSE_FILE=$ComposeFile bash -s"

$apiUrl = if ($Mode -eq "https") {
    Write-Host "HTTPS mode: configure nginx + certbot on server (see deploy/YANDEX_CLOUD.md)" -ForegroundColor Yellow
    "https://api.YOUR-DOMAIN.ru"
} else {
    "http://${ServerIp}:8000"
}

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "Backend deployed!" -ForegroundColor Green
Write-Host "API URL: $apiUrl" -ForegroundColor Green
Write-Host "Health:  ${apiUrl}/health" -ForegroundColor Green
Write-Host "Swagger: ${apiUrl}/docs" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Green

if ($Mode -eq "http") {
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Open port 8000 in Yandex Cloud security group (TCP 8000 from 0.0.0.0/0)"
    Write-Host "2. Test: curl ${apiUrl}/health"
    Write-Host "3. For APK, add $ServerIp to android/.../network_security_config.xml (cleartext)"
    Write-Host "4. Build APK:"
    Write-Host "   cd ..\kis-kis_app"
    Write-Host "   .\scripts\build_demo_apk.ps1 -ApiUrl `"$apiUrl`""
}

Remove-Item $archive -Force -ErrorAction SilentlyContinue
