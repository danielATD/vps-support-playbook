# VPS support checks for Windows Server: why can't the customer connect with Remote Desktop?
# Read only, except where a function name says otherwise. Works on Windows Server 2019, 2022 and 2025.

function Test-VpsPort {
    <# TCP connect with a timeout. State is Open, Refused (a reset came back) or Timeout (dropped). #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$ComputerName,
        [Parameter(Mandatory)][int]$Port,
        [int]$TimeoutMs = 3000
    )
    $client = [System.Net.Sockets.TcpClient]::new()
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $task = $client.ConnectAsync($ComputerName, $Port)
        $done = $task.Wait($TimeoutMs)
        $sw.Stop()
        if (-not $done) { $state = 'Timeout' }
        elseif ($client.Connected) { $state = 'Open' }
        else { $state = 'Timeout' }
    }
    catch {
        $sw.Stop()
        $inner = $_.Exception
        while ($inner.InnerException) { $inner = $inner.InnerException }
        if ($inner -is [System.Net.Sockets.SocketException] -and $inner.SocketErrorCode -eq 'ConnectionRefused') { $state = 'Refused' }
        else { $state = 'Timeout' }
    }
    finally { $client.Dispose() }
    [pscustomobject]@{ ComputerName = $ComputerName; Port = $Port; State = $state; Ms = [math]::Round($sw.Elapsed.TotalMilliseconds, 1) }
}

function Get-RdpState {
    <# Everything that decides whether Remote Desktop can work on this server, as one object. #>
    [CmdletBinding()]
    param()
    $ts = 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server'
    $tcp = "$ts\WinStations\RDP-Tcp"
    $deny = (Get-ItemProperty -Path $ts -Name fDenyTSConnections -ErrorAction SilentlyContinue).fDenyTSConnections
    $port = (Get-ItemProperty -Path $tcp -Name PortNumber -ErrorAction SilentlyContinue).PortNumber
    if (-not $port) { $port = 3389 }
    $nla = (Get-ItemProperty -Path $tcp -Name UserAuthentication -ErrorAction SilentlyContinue).UserAuthentication
    $svc = Get-Service -Name TermService -ErrorAction SilentlyContinue
    $rules = @(Get-NetFirewallRule -DisplayGroup 'Remote Desktop' -Direction Inbound -ErrorAction SilentlyContinue)
    $listen = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    $disk = Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DeviceID='$($env:SystemDrive)'"
    $pending = (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') -or
               (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')
    [pscustomobject]@{
        Computer          = $env:COMPUTERNAME
        OS                = $os.Caption
        RdpEnabled        = ($deny -eq 0)
        NlaRequired       = ($nla -eq 1)
        Port              = [int]$port
        ServiceStatus     = if ($svc) { [string]$svc.Status } else { 'Missing' }
        FirewallRules     = $rules.Count
        FirewallEnabled   = @($rules | Where-Object { $_.Enabled -eq 'True' }).Count
        Listening         = ($listen.Count -gt 0)
        SystemDriveFreePct = if ($disk.Size) { [math]::Round(100 * $disk.FreeSpace / $disk.Size, 1) } else { $null }
        MemoryFreePct     = [math]::Round(100 * $os.FreePhysicalMemory / $os.TotalVisibleMemorySize, 1)
        LastBoot          = $os.LastBootUpTime.ToString('yyyy-MM-dd HH:mm')
        PendingReboot     = $pending
    }
}

function Get-RdpVerdict {
    <# Which layer stops Remote Desktop, from a Get-RdpState object (or a hashtable with the same keys). #>
    [CmdletBinding()]
    param([Parameter(Mandatory)]$State)
    $s = $State
    if (-not $s.RdpEnabled) {
        return [pscustomobject]@{ Layer = 'system'; Summary = 'Remote Desktop is turned off in the system settings (fDenyTSConnections = 1).'
            Next = 'From the console: System Properties, Remote, Allow remote connections. Or Set-ItemProperty fDenyTSConnections 0.' }
    }
    if ($s.ServiceStatus -ne 'Running') {
        return [pscustomobject]@{ Layer = 'service'; Summary = "The Remote Desktop service (TermService) is $($s.ServiceStatus)."
            Next = 'Start-Service TermService from the console, then read the System log for why it stopped.' }
    }
    if (-not $s.Listening) {
        return [pscustomobject]@{ Layer = 'service'; Summary = "Nothing listens on port $($s.Port)."
            Next = 'Check the RDP port in the registry (PortNumber) and restart TermService.' }
    }
    if ($s.FirewallEnabled -lt 1) {
        return [pscustomobject]@{ Layer = 'firewall'; Summary = "Windows Firewall has no enabled inbound rule for Remote Desktop ($($s.FirewallRules) rules, all off)."
            Next = 'Enable-NetFirewallRule -DisplayGroup "Remote Desktop", after confirming the customer did not turn it off on purpose.' }
    }
    if ($null -ne $s.SystemDriveFreePct -and $s.SystemDriveFreePct -lt 5) {
        return [pscustomobject]@{ Layer = 'system'; Summary = "The system drive is almost full ($($s.SystemDriveFreePct)% free); logons can fail."
            Next = 'Free space from the console with the customer, then try again.' }
    }
    if ($s.Port -ne 3389) {
        return [pscustomobject]@{ Layer = 'client'; Summary = "Remote Desktop works on this server, on port $($s.Port), not 3389."
            Next = "Tell the customer to connect to <ip>:$($s.Port)." }
    }
    [pscustomobject]@{ Layer = 'client'; Summary = 'Remote Desktop is on, the service runs, the port listens and the firewall allows it.'
        Next = 'Test the port from outside (vpscheck reach), then look at the customer side: address, credentials, their network.' }
}

Export-ModuleMember -Function Test-VpsPort, Get-RdpState, Get-RdpVerdict
