<#
.SYNOPSIS
  Copies recent Wazuh / Suricata / Zeek logs from the Ubuntu (WSL) lab into logs\<date_time>\.
.EXAMPLE
  .\Export-LabLogs.ps1            # last 2000 lines of each log
  .\Export-LabLogs.ps1 -Lines 500
#>
param([int]$Lines = 2000)
$ErrorActionPreference = 'Stop'

$lab   = Split-Path $PSScriptRoot -Parent
$stamp = (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd_HHmmss') + 'Z'
$dest  = Join-Path $lab "logs\$stamp"
$rules = Join-Path $lab 'rules'

function ConvertTo-WslPath([string]$p) {
    $full = [IO.Path]::GetFullPath($p)
    '/mnt/' + $full.Substring(0, 1).ToLower() + $full.Substring(2).Replace('\', '/')
}

$script = ConvertTo-WslPath (Join-Path $lab 'wsl\export-logs.sh')
wsl.exe -u root -e bash $script (ConvertTo-WslPath $dest) (ConvertTo-WslPath $rules) $Lines
if ($LASTEXITCODE -ne 0) { throw "Export failed inside WSL (exit $LASTEXITCODE). Is the lab running?" }

Write-Host ""
Write-Host "Logs saved in: $dest"
Write-Host "Write this folder name in the ticket's Evidence section (section 11): logs\$stamp"
