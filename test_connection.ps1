# Advanced Connection Test Script
# Run as Administrator

Write-Host "Advanced Network Diagnostics" -ForegroundColor Cyan
Write-Host "=" * 60

# 1. Check for network isolation features
Write-Host "`n[1] Checking Windows network isolation features..."
$networkIsolation = Get-NetFirewallSetting -PolicyStore ActiveStore | Select-Object EnablePacketQueuing, NetworkIsolation
Write-Host "Network Isolation: $($networkIsolation.NetworkIsolation)" -ForegroundColor Yellow

# 2. Check Hyper-V firewall (can interfere with VirtualBox)
Write-Host "`n[2] Checking for Hyper-V network interference..."
$hyperv = Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All -ErrorAction SilentlyContinue
if ($hyperv -and $hyperv.State -eq "Enabled") {
    Write-Host "⚠ Hyper-V is enabled - this can interfere with VirtualBox NAT" -ForegroundColor Yellow

    # Check if WSL is using Hyper-V firewall
    $wslAdapter = Get-NetAdapter | Where-Object { $_.Name -like "*WSL*" }
    if ($wslAdapter) {
        Write-Host "  WSL with Hyper-V firewall detected" -ForegroundColor Yellow
        Write-Host "  This may create network isolation" -ForegroundColor Yellow
    }
} else {
    Write-Host "✓ Hyper-V not interfering" -ForegroundColor Green
}

# 3. Test if we can listen on all interfaces
Write-Host "`n[3] Checking server binding..."
$connections = Get-NetTCPConnection -LocalPort 5555 -State Listen -ErrorAction SilentlyContinue
foreach ($conn in $connections) {
    Write-Host "  Listening on: $($conn.LocalAddress):$($conn.LocalPort)" -ForegroundColor Gray
    if ($conn.LocalAddress -eq "0.0.0.0" -or $conn.LocalAddress -eq "::") {
        Write-Host "  ✓ Bound to all interfaces" -ForegroundColor Green
    }
}

# 4. Check firewall default rules
Write-Host "`n[4] Checking firewall default inbound behavior..."
$profiles = Get-NetFirewallProfile
foreach ($profile in $profiles) {
    Write-Host "  $($profile.Name): Default Inbound = $($profile.DefaultInboundAction)" -ForegroundColor Gray
    if ($profile.DefaultInboundAction -eq "Block") {
        Write-Host "    (Blocking by default - rules must explicitly allow)" -ForegroundColor Yellow
    }
}

# 5. Try to identify what's blocking (check rule order/priority)
Write-Host "`n[5] Looking for conflicting inbound rules on port 5555..."
$port5555Rules = Get-NetFirewallRule -Direction Inbound -Enabled True |
    Get-NetFirewallPortFilter |
    Where-Object { $_.LocalPort -eq 5555 -or $_.LocalPort -eq "Any" } |
    Select-Object -First 10

if ($port5555Rules) {
    Write-Host "  Found rules affecting port 5555:" -ForegroundColor Yellow
    foreach ($filter in $port5555Rules) {
        $rule = Get-NetFirewallRule -AssociatedNetFirewallPortFilter $filter
        $action = if ($rule.Action -eq "Allow") { "ALLOW" } else { "BLOCK" }
        $color = if ($rule.Action -eq "Allow") { "Green" } else { "Red" }
        Write-Host "    [$action] $($rule.DisplayName)" -ForegroundColor $color
    }
}

# 6. Test with Python directly
Write-Host "`n[6] Testing if Python can receive connections..."
Write-Host "  Attempting connection to localhost:5555..."
try {
    $tcpClient = New-Object System.Net.Sockets.TcpClient
    $tcpClient.Connect("127.0.0.1", 5555)
    $tcpClient.Close()
    Write-Host "  ✓ Python is accepting connections" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Cannot connect to Python server!" -ForegroundColor Red
    Write-Host "    Error: $($_.Exception.Message)" -ForegroundColor Red
}

# 7. Suggest solutions
Write-Host "`n" + "=" * 60
Write-Host "SUGGESTED SOLUTIONS:" -ForegroundColor Cyan
Write-Host "=" * 60

Write-Host "`nOption 1: Temporarily disable Windows Firewall to test"
Write-Host "  Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled False" -ForegroundColor Yellow
Write-Host "  Then test from VM, then re-enable:" -ForegroundColor Gray
Write-Host "  Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled True" -ForegroundColor Yellow

Write-Host "`nOption 2: Add VirtualBox-specific rule"
Write-Host '  New-NetFirewallRule -DisplayName "VBox NAT Allow" -Direction Inbound -Action Allow -InterfaceAlias "Ethernet 4"' -ForegroundColor Yellow

Write-Host "`nOption 3: Check if Windows is treating VirtualBox traffic as Public"
Write-Host "  The firewall might need rules for Public profile specifically" -ForegroundColor Gray

Write-Host ""
