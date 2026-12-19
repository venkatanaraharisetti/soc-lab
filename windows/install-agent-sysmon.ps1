# Run in an ADMINISTRATOR PowerShell:
#   powershell -ExecutionPolicy Bypass -File C:\Users\Venkata\Claud\soc-lab\windows\install-agent-sysmon.ps1
# Replaces the Wazuh 5.0.0-rc3 agent with 4.14.11, enrolls it to the Wazuh manager in WSL
# (reached via localhost forwarding), installs Sysmon, and ships Sysmon events to Wazuh.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$agentDir = 'C:\Program Files (x86)\ossec-agent'

if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Run this from an Administrator PowerShell.'
}

# 1. Back up and remove the old agent
$old = Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
       Where-Object { $_.DisplayName -like 'Wazuh Agent*' }
if ($old) {
    $bak = Join-Path $here 'old-agent-backup'
    New-Item -ItemType Directory -Force $bak | Out-Null
    foreach ($f in 'ossec.conf','client.keys','VERSION.json') { if (Test-Path "$agentDir\$f") { Copy-Item "$agentDir\$f" $bak -Force } }
    Write-Host "Old agent $($old.DisplayVersion) backed up to $bak; uninstalling..."
    Stop-Service WazuhSvc -ErrorAction SilentlyContinue
    foreach ($o in $old) {
        $code = $o.PSChildName
        Start-Process msiexec.exe -ArgumentList "/x $code /qn /norestart" -Wait
    }
}

# 2. Install agent 4.14.11 and enroll to the manager in WSL
Write-Host 'Installing Wazuh agent 4.14.11...'
Start-Process msiexec.exe -Wait -ArgumentList @(
    '/i', "`"$here\wazuh-agent-4.14.11-1.msi`"", '/qn',
    'WAZUH_MANAGER=127.0.0.1', "WAZUH_AGENT_NAME=$env:COMPUTERNAME", 'WAZUH_REGISTRATION_SERVER=127.0.0.1'
)

# 3. Install Sysmon with the SwiftOnSecurity config
Write-Host 'Installing Sysmon...'
$sysmon = Join-Path $here 'Sysmon\Sysmon64.exe'
if (Get-Service Sysmon64 -ErrorAction SilentlyContinue) {
    & $sysmon -c "$here\sysmonconfig.xml"
} else {
    & $sysmon -accepteula -i "$here\sysmonconfig.xml"
}

# 4. Ship Sysmon events to Wazuh
$conf = "$agentDir\ossec.conf"
$xml = Get-Content $conf -Raw
if ($xml -notmatch 'Microsoft-Windows-Sysmon/Operational') {
    $block = @"
  <localfile>
    <location>Microsoft-Windows-Sysmon/Operational</location>
    <log_format>eventchannel</log_format>
  </localfile>
</ossec_config>
"@
    $idx = $xml.LastIndexOf('</ossec_config>')
    $xml = $xml.Substring(0, $idx) + $block + $xml.Substring($idx + '</ossec_config>'.Length)
    Set-Content -Path $conf -Value $xml -Encoding ASCII
}

# 5. Velociraptor client (MSI repacked with the WSL server's config)
$velo = Join-Path $here 'velociraptor-client.msi'
if (Test-Path $velo) {
    Write-Host 'Installing Velociraptor client...'
    Start-Process msiexec.exe -Wait -ArgumentList @('/i', "`"$velo`"", '/qn')
} else { Write-Warning 'velociraptor-client.msi not found yet - skipped' }

# 6. Start
Restart-Service WazuhSvc
Start-Sleep 5
Get-Service WazuhSvc, Sysmon64, Velociraptor -ErrorAction SilentlyContinue | Format-Table Name, Status
Get-Content "$agentDir\ossec.log" -Tail 8
Write-Host "`nDone. Tell Claude 'agent done'."
