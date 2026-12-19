<#
.SYNOPSIS
  Opens a new SOC ticket PDF from the blank template. Keeps it only if you save information in it.

.DESCRIPTION
  Copies SOC_Incident_Ticket_Template.pdf to Tickets\<TicketId>.pdf and opens it, so the
  template itself is never edited. With no -TicketId, picks the next free number for this
  year: SOC-2026-00001, SOC-2026-00002, ...

  A ticket you close without saving is still byte-for-byte the blank template. A hidden
  watcher deletes it as soon as the PDF viewer lets go of the file, and every run also
  sweeps away any such leftover, so its number is reused by the next ticket.

.EXAMPLE
  .\New-SocTicket.ps1
  .\New-SocTicket.ps1 -TicketId SOC-2026-00123
#>
param(
    [string]$TicketId,
    [switch]$NoOpen,
    [string]$WatchPath      # internal: used by the hidden watcher process
)
$ErrorActionPreference = 'Stop'

$template = Join-Path $PSScriptRoot 'SOC_Incident_Ticket_Template.pdf'
$tickets  = Join-Path $PSScriptRoot 'Tickets'
if (-not (Test-Path $template)) { throw "Template not found: $template" }
$templateHash = (Get-FileHash $template -Algorithm SHA256).Hash

function Test-Unsaved([string]$Path) {
    # True when the ticket was never saved: it is identical to the blank template.
    (Test-Path $Path) -and ((Get-FileHash $Path -Algorithm SHA256).Hash -eq $templateHash)
}

function Test-Locked([string]$Path) {
    try {
        $s = [IO.File]::Open($Path, 'Open', 'ReadWrite', 'None')
        $s.Close()
        return $false
    } catch {
        return $true
    }
}

# ---- hidden watcher: wait for the viewer to close the ticket, then drop it if unsaved ----
if ($WatchPath) {
    # Give the viewer up to 2 minutes to open (and lock) the file.
    $deadline = (Get-Date).AddMinutes(2)
    while (-not (Test-Locked $WatchPath) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 2 }
    if (-not (Test-Locked $WatchPath)) { return }   # viewer never locks it: the next run's sweep cleans up
    # Wait (up to 24 h) for the viewer to release it.
    $deadline = (Get-Date).AddHours(24)
    while ((Test-Path $WatchPath) -and (Test-Locked $WatchPath) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 3
    }
    Start-Sleep -Seconds 2                            # let a final save finish writing
    if (-not (Test-Locked $WatchPath) -and (Test-Unsaved $WatchPath)) {
        Remove-Item -LiteralPath $WatchPath -Force
    }
    return
}

New-Item -ItemType Directory -Force $tickets | Out-Null

# ---- sweep: remove earlier tickets that were opened but never saved ----
Get-ChildItem $tickets -Filter 'SOC-*.pdf' | ForEach-Object {
    if ((Test-Unsaved $_.FullName) -and -not (Test-Locked $_.FullName)) {
        Remove-Item -LiteralPath $_.FullName -Force
    }
}

# ---- pick the ticket ID ----
if (-not $TicketId) {
    $year = (Get-Date).ToUniversalTime().Year
    $numbers = Get-ChildItem $tickets -Filter "SOC-$year-*.pdf" | ForEach-Object {
        if ($_.BaseName -match "^SOC-$year-(\d{5})$") { [int]$Matches[1] }
    }
    $next = 1
    if ($numbers) { $next = [int]($numbers | Measure-Object -Maximum).Maximum + 1 }
    $TicketId = 'SOC-{0}-{1:D5}' -f $year, $next
}

$dest = Join-Path $tickets "$TicketId.pdf"
if (Test-Path $dest) { throw "A ticket with this ID already exists: $dest" }

Copy-Item $template $dest
(Get-Item $dest).IsReadOnly = $false   # the template is read-only; the ticket must not be

Write-Host "Opened ticket: $dest"
Write-Host "Press Save (Ctrl+S) to keep it. If you close it without saving, it is deleted."

if (-not $NoOpen) {
    Start-Process $dest
    Start-Process powershell -WindowStyle Hidden -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass',
        '-File', "`"$PSCommandPath`"", '-WatchPath', "`"$dest`"")
}
