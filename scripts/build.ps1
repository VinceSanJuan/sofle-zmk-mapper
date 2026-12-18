# Build Sofle firmware locally in Docker. Output: firmware\<artifact-name>.uf2
# Usage: .\scripts\build.ps1 [-Reset] [-Artifacts nice_sofle_left_oled,nice_sofle_right_oled]
param(
    [string[]]$Artifacts = @("nice_sofle_left_oled", "nice_sofle_right_oled"),
    [switch]$Reset  # also build settings_reset
)
# "Continue": docker/west write progress to stderr; with "Stop" Windows PowerShell 5.1 treats that as an error.
$ErrorActionPreference = "Continue"
$repo = Split-Path $PSScriptRoot
if ($Reset) { $Artifacts += "nice_settings_reset" }

function Test-Docker { cmd /c "docker info >nul 2>&1"; return $LASTEXITCODE -eq 0 }
if (-not (Test-Docker)) {
    Write-Host "Starting Docker Desktop..."
    Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
    $deadline = (Get-Date).AddMinutes(3)
    do { Start-Sleep 3 } until ((Test-Docker) -or (Get-Date) -gt $deadline)
    if (-not (Test-Docker)) { throw "Docker did not start." }
}

docker run --rm -v "${repo}:/zmk-config" -v sofle-zmk-west:/west -w /west `
    zmkfirmware/zmk-build-arm:stable python3 /zmk-config/scripts/build_targets.py @Artifacts
if ($LASTEXITCODE -ne 0) { throw "Build failed." }
Write-Host "Done. Files in $repo\firmware"
