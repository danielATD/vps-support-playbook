# Windows Server lab, run on a GitHub hosted runner (throwaway machine): break Remote Desktop three ways, one at a time,
# run Invoke-RdpCheck.ps1 after each, put it back, and check again. Output goes to the folder given.
param([string]$Out = 'windows-run')
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Out | Out-Null
$check = Join-Path $PSScriptRoot '..\windows\Invoke-RdpCheck.ps1'
$ts = 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server'

function Save-Check([string]$Name, [string]$Title, [string[]]$Commands) {
    $file = Join-Path $Out "rdp-$Name.txt"
    "### $Title" | Set-Content $file
    foreach ($c in $Commands) {
        "PS> $c" | Add-Content $file
        try { Invoke-Expression $c } catch { "error: $($_.Exception.Message)" | Add-Content $file }
    }
    Start-Sleep -Seconds 3
    & $check | Out-String -Width 160 | Add-Content $file
    "exit code $LASTEXITCODE" | Add-Content $file
    & $check -Json -OutFile (Join-Path $Out "rdp-$Name.json")
    Get-Content $file
}

Save-Check '1-as-found' 'As the runner comes' @()
Save-Check '2-firewall-off' 'Fault: the Remote Desktop firewall rules turned off' @("Disable-NetFirewallRule -DisplayGroup 'Remote Desktop'")
Save-Check '3-firewall-back' 'Fix: rules on again' @("Enable-NetFirewallRule -DisplayGroup 'Remote Desktop'")
Save-Check '4-rdp-off' 'Fault: Remote Desktop turned off in the system settings' @("Set-ItemProperty '$ts' -Name fDenyTSConnections -Value 1")
Save-Check '5-rdp-back' 'Fix: Remote Desktop allowed again' @("Set-ItemProperty '$ts' -Name fDenyTSConnections -Value 0")
Save-Check '6-service-stopped' 'Fault: the Remote Desktop service stopped' @("Stop-Service TermService -Force")
Save-Check '7-service-back' 'Fix: service started' @("Start-Service TermService")
exit 0
