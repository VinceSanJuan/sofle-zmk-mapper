# Wait for the latest GitHub Actions build, download the firmware, flash both Sofle halves.
# Needs GitHub CLI: winget install GitHub.cli ; gh auth login
# Usage: .\scripts\flash.ps1 [-Branch main] [-RunId 123456]
param(
    [string]$Branch = "main",
    [string]$RunId,
    [string]$Left = "nice_sofle_left_oled",
    [string]$Right = "nice_sofle_right_oled"
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)

if (-not $RunId) {
    $RunId = gh run list --workflow build.yml --branch $Branch --limit 1 --json databaseId --jq ".[0].databaseId"
    if (-not $RunId) { throw "No build run found on branch '$Branch'." }
}
Write-Host "Waiting for build run $RunId ..."
gh run watch $RunId --exit-status
if ($LASTEXITCODE -ne 0) { throw "Build failed. See: gh run view $RunId --log-failed" }

$dir = Join-Path $env:TEMP "sofle-fw-$RunId"
if (-not (Test-Path $dir)) { gh run download $RunId -n firmware -D $dir }

function Get-NiceNano { Get-Volume | Where-Object FileSystemLabel -eq "NICENANO" | Select-Object -First 1 }

function Flash-Half([string]$side, [string]$name) {
    $uf2 = Join-Path $dir "$name.uf2"
    if (-not (Test-Path $uf2)) { throw "Missing $uf2" }
    while (Get-NiceNano) { Start-Sleep -Milliseconds 500 }  # earlier half still mounted
    Write-Host "Plug the $side half DIRECTLY into a PC USB port (no hub/dock), then press its BOOTLOADER key (Raise layer)..."
    while (-not ($vol = Get-NiceNano)) { Start-Sleep -Milliseconds 500 }
    Write-Host "Copying $name.uf2 to $($vol.DriveLetter):\"
    try { Copy-Item $uf2 "$($vol.DriveLetter):\" } catch { }  # drive disconnects when flash completes
    while (Get-NiceNano) { Start-Sleep -Milliseconds 500 }
    Write-Host "$side done."
}

Flash-Half "LEFT" $Left
Flash-Half "RIGHT" $Right
Write-Host "Both halves flashed."
