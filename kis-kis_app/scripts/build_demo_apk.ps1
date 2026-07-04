param(
    [Parameter(Mandatory = $true)]
    [string]$ApiUrl
)

$ErrorActionPreference = "Stop"

$ApiUrl = $ApiUrl.TrimEnd("/")

Write-Host "Building demo APK for API: $ApiUrl" -ForegroundColor Cyan

$AppRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$networkConfig = Join-Path $AppRoot "android\app\src\main\res\xml\network_security_config.xml"
$networkBackup = Join-Path $AppRoot "android\app\network_security_config.xml.bak"

$uri = [Uri]$ApiUrl
$isHttp = $uri.Scheme -eq "http"

if ($isHttp) {
    $apiHost = $uri.Host
    Write-Host "HTTP mode: allowing cleartext for host $apiHost" -ForegroundColor Yellow
    Copy-Item $networkConfig $networkBackup -Force
    @"
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false">
        <trust-anchors>
            <certificates src="system" />
        </trust-anchors>
    </base-config>
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="true">$apiHost</domain>
    </domain-config>
</network-security-config>
"@ | Set-Content $networkConfig -Encoding UTF8
}

Push-Location $AppRoot

try {
    flutter pub get
    flutter build apk --release `
        --dart-define=APP_ENV=production `
        --dart-define=API_BASE_URL=$ApiUrl `
        --dart-define=ENABLE_RIVE_AVATAR=true

    $apk = Join-Path (Get-Location) "build\app\outputs\flutter-apk\app-release.apk"
    if (Test-Path $apk) {
        $dest = Join-Path (Get-Location) "build\kis-kis-demo.apk"
        Copy-Item $apk $dest -Force
        Write-Host ""
        Write-Host "APK ready:" -ForegroundColor Green
        Write-Host $dest
        Write-Host ""
        Write-Host "Send this file to testers. They need to allow install from unknown sources."
    } else {
        Write-Error "APK not found at $apk"
    }
} finally {
    Pop-Location
    if ($isHttp -and (Test-Path $networkBackup)) {
        Move-Item $networkBackup $networkConfig -Force
        Write-Host "Restored network_security_config.xml" -ForegroundColor DarkGray
    }
}
