BeforeAll {
    Import-Module (Join-Path $PSScriptRoot '..\VpsSupport.psm1') -Force
    function Get-TestState([hashtable]$Change) {
        $s = @{ RdpEnabled = $true; ServiceStatus = 'Running'; Listening = $true; FirewallRules = 3; FirewallEnabled = 3
                SystemDriveFreePct = 40; Port = 3389 }
        foreach ($k in $Change.Keys) { $s[$k] = $Change[$k] }
        [pscustomobject]$s
    }
}

Describe 'Get-RdpVerdict' {
    It 'blames the system setting when Remote Desktop is turned off' {
        (Get-RdpVerdict -State (Get-TestState @{ RdpEnabled = $false })).Layer | Should -Be 'system'
    }
    It 'checks the setting before the service' {
        (Get-RdpVerdict -State (Get-TestState @{ RdpEnabled = $false; ServiceStatus = 'Stopped' })).Summary | Should -Match 'turned off'
    }
    It 'blames the service when TermService is stopped' {
        $v = Get-RdpVerdict -State (Get-TestState @{ ServiceStatus = 'Stopped' })
        $v.Layer | Should -Be 'service'
        $v.Summary | Should -Match 'Stopped'
    }
    It 'blames the service when nothing listens' {
        (Get-RdpVerdict -State (Get-TestState @{ Listening = $false })).Layer | Should -Be 'service'
    }
    It 'blames the firewall when every Remote Desktop rule is off' {
        $v = Get-RdpVerdict -State (Get-TestState @{ FirewallEnabled = 0 })
        $v.Layer | Should -Be 'firewall'
        $v.Next | Should -Match 'Enable-NetFirewallRule'
    }
    It 'blames the system when the system drive is almost full' {
        (Get-RdpVerdict -State (Get-TestState @{ SystemDriveFreePct = 2.5 })).Layer | Should -Be 'system'
    }
    It 'tells the customer the right port when RDP runs on another one' {
        $v = Get-RdpVerdict -State (Get-TestState @{ Port = 3390 })
        $v.Layer | Should -Be 'client'
        $v.Next | Should -Match '3390'
    }
    It 'points to the customer side when everything on the server is fine' {
        (Get-RdpVerdict -State (Get-TestState @{})).Layer | Should -Be 'client'
    }
}

Describe 'Test-VpsPort' {
    It 'reports Open for a port with a listener' {
        $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
        $l.Start()
        try {
            $r = Test-VpsPort -ComputerName 127.0.0.1 -Port $l.LocalEndpoint.Port
            $r.State | Should -Be 'Open'
        }
        finally { $l.Stop() }
    }
    It 'reports Refused for a closed local port' {
        $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
        $l.Start(); $p = $l.LocalEndpoint.Port; $l.Stop()
        (Test-VpsPort -ComputerName 127.0.0.1 -Port $p -TimeoutMs 2000).State | Should -BeIn @('Refused', 'Timeout')
    }
    It 'reports Timeout for an address that drops packets' {
        $blackhole = '10.255.255.1'  # a private address that nobody answers
        (Test-VpsPort -ComputerName $blackhole -Port 3389 -TimeoutMs 800).State | Should -Be 'Timeout'
    }
}

Describe 'Get-RdpState on this machine' -Tag 'Live' {
    It 'returns every field the verdict needs' {
        $s = Get-RdpState
        foreach ($k in 'RdpEnabled', 'ServiceStatus', 'Listening', 'FirewallEnabled', 'Port', 'SystemDriveFreePct') {
            $s.PSObject.Properties.Name | Should -Contain $k
        }
        $s.Port | Should -BeGreaterThan 0
    }
}
