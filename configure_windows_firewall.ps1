<#
.SYNOPSIS
    Configures minimal Windows Firewall inbound rules for Signify mDNS discovery
    and Raspberry Pi camera streaming (TCP 8000, UDP 5353, UDP 8001).
.DESCRIPTION
    Run in an elevated (Administrator) PowerShell prompt:
        powershell -ExecutionPolicy Bypass -File configure_windows_firewall.ps1
    Optionally pass -SwitchWifiToPrivate to set the active Wi-Fi profile to Private.
#>
param(
    [int]$ServerPort = 8000,
    [int]$UdpFallbackPort = 8001,
    [switch]$SwitchWifiToPrivate
)

$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Error "Administrator privileges are required to modify Windows Firewall rules. Right-click PowerShell and select 'Run as administrator'."
    exit 1
}

if ($SwitchWifiToPrivate) {
    Get-NetConnectionProfile | Where-Object { $_.InterfaceAlias -match "Wi-Fi|Ethernet" } | ForEach-Object {
        if ($_.NetworkCategory -ne "Private") {
            Write-Host "Setting network profile '$($_.Name)' ($($_.InterfaceAlias)) to Private..."
            Set-NetConnectionProfile -InterfaceIndex $_.InterfaceIndex -NetworkCategory Private
        }
    }
}

$rules = @(
    @{
        Name = "Signify-Server-TCP-$ServerPort"
        DisplayName = "Signify Server HTTP/WebSocket (TCP $ServerPort In)"
        Protocol = "TCP"
        LocalPort = $ServerPort
    },
    @{
        Name = "Signify-mDNS-UDP-5353"
        DisplayName = "Signify mDNS Discovery (UDP 5353 In)"
        Protocol = "UDP"
        LocalPort = 5353
    },
    @{
        Name = "Signify-Fallback-UDP-$UdpFallbackPort"
        DisplayName = "Signify Local Discovery Fallback (UDP $UdpFallbackPort In)"
        Protocol = "UDP"
        LocalPort = $UdpFallbackPort
    }
)

foreach ($r in $rules) {
    $existing = Get-NetFirewallRule -Name $r.Name -ErrorAction SilentlyContinue
    if ($existing) {
        Remove-NetFirewallRule -Name $r.Name
    }
    New-NetFirewallRule `
        -Name $r.Name `
        -DisplayName $r.DisplayName `
        -Enabled True `
        -Direction Inbound `
        -Profile Private,Public `
        -Action Allow `
        -Protocol $r.Protocol `
        -LocalPort $r.LocalPort `
        -RemoteAddress LocalSubnet | Out-Null
    Write-Host "[OK] Configured rule: $($r.DisplayName) (LocalSubnet only)"
}

Write-Host "`nSignify Windows Firewall rules configured successfully."
Get-NetFirewallRule -Name "Signify-*" | Select-Object DisplayName, Enabled, Direction, Profile, Action | Format-Table -AutoSize
