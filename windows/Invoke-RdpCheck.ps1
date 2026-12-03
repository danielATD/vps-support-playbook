<#
.SYNOPSIS
  Why can't the customer connect with Remote Desktop? Run on the Windows Server (console or any remote session).
.EXAMPLE
  ./Invoke-RdpCheck.ps1
  ./Invoke-RdpCheck.ps1 -Json -OutFile rdp.json
  Exit code: 0 when RDP should work, 2 when a layer on the server blocks it.
#>
[CmdletBinding()]
param([switch]$Json, [string]$OutFile)
Import-Module (Join-Path $PSScriptRoot 'VpsSupport.psm1') -Force
$state = Get-RdpState
$verdict = Get-RdpVerdict -State $state
$port = Test-VpsPort -ComputerName 127.0.0.1 -Port $state.Port -TimeoutMs 2000
if ($Json) {
    $doc = [pscustomobject]@{ State = $state; LocalPort = $port; Verdict = $verdict } | ConvertTo-Json -Depth 4
    if ($OutFile) { $doc | Set-Content -Path $OutFile -Encoding utf8 } else { $doc }
}
else {
    $state | Format-List | Out-String -Width 160
    "Local test of port $($port.Port): $($port.State) in $($port.Ms) ms"
    ''
    "Verdict: $($verdict.Layer.ToUpper()). $($verdict.Summary)"
    "Next:    $($verdict.Next)"
}
if ($verdict.Layer -eq 'client') { exit 0 } else { exit 2 }
