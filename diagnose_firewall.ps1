# Zotero Bridge Firewall Diagnostic Script
# Run as Administrator

Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "Zotero Bridge Firewall Diagnostics" -ForegroundColor Cyan
Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host ""

# 1. Check if running as admin
Write-Host "[1] Checking administrator privileges..." -ForegroundColor Yellow
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($isAdmin) {
    Write-Host "    ✓ Running as Administrator" -ForegroundColor Green
} else {
    Write-Host "    ✗ NOT running as Administrator - some checks may fail" -ForegroundColor Red
}
Write-Host ""

# 2. Check if server is running
Write-Host "[2] Checking if Zotero Bridge server is running..." -ForegroundColor Yellow
$serverProcess = Get-NetTCPConnection -LocalPort 5555 -State Listen -ErrorAction SilentlyContinue
if ($serverProcess) {
    Write-Host "    ✓ Server is listening on port 5555" -ForegroundColor Green
    $process = Get-Process -Id $serverProcess.OwningProcess -ErrorAction SilentlyContinue
    Write-Host "    Process: $($process.Name) (PID: $($process.Id))" -ForegroundColor Gray
    Write-Host "    Path: $($process.Path)" -ForegroundColor Gray
    Write-Host "    LocalAddress: $($serverProcess.LocalAddress)" -ForegroundColor Gray
} else {
    Write-Host "    ✗ Server is NOT listening on port 5555" -ForegroundColor Red
    Write-Host "    Start the server first!" -ForegroundColor Red
}
Write-Host ""

# 3. Test local connectivity
Write-Host "[3] Testing local connectivity..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:5555/health" -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop
    Write-Host "    ✓ localhost:5555 responds: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "    ✗ localhost:5555 failed: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

# 4. Get network adapters and IPs
Write-Host "[4] Network adapters and IP addresses..." -ForegroundColor Yellow
$adapters = Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" } | Select-Object IPAddress, InterfaceAlias
foreach ($adapter in $adapters) {
    Write-Host "    $($adapter.InterfaceAlias): $($adapter.IPAddress)" -ForegroundColor Gray
}
Write-Host ""

# 5. Check firewall profile status
Write-Host "[5] Windows Firewall profile status..." -ForegroundColor Yellow
$profiles = Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction
foreach ($profile in $profiles) {
    $status = if ($profile.Enabled) { "ON" } else { "OFF" }
    $color = if ($profile.Enabled) { "Yellow" } else { "Green" }
    Write-Host "    $($profile.Name): $status (Default Inbound: $($profile.DefaultInboundAction))" -ForegroundColor $color
}
Write-Host ""

# 6. Check Zotero Bridge firewall rules
Write-Host "[6] Firewall rules for Zotero Bridge..." -ForegroundColor Yellow
$zoteroRules = Get-NetFirewallRule | Where-Object { $_.DisplayName -like "*Zotero*" }
if ($zoteroRules) {
    foreach ($rule in $zoteroRules) {
        Write-Host "    Rule: $($rule.DisplayName)" -ForegroundColor Gray
        Write-Host "      Enabled: $($rule.Enabled)" -ForegroundColor Gray
        Write-Host "      Direction: $($rule.Direction)" -ForegroundColor Gray
        Write-Host "      Action: $($rule.Action)" -ForegroundColor Gray
        Write-Host "      Profile: $($rule.Profile)" -ForegroundColor Gray

        # Get port filter
        $portFilter = $rule | Get-NetFirewallPortFilter -ErrorAction SilentlyContinue
        if ($portFilter) {
            Write-Host "      Protocol: $($portFilter.Protocol)" -ForegroundColor Gray
            Write-Host "      LocalPort: $($portFilter.LocalPort)" -ForegroundColor Gray
            Write-Host "      RemotePort: $($portFilter.RemotePort)" -ForegroundColor Gray
        }

        # Get application filter
        $appFilter = $rule | Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue
        if ($appFilter -and $appFilter.Program -ne "Any") {
            Write-Host "      Program: $($appFilter.Program)" -ForegroundColor Gray
        }

        # Get address filter
        $addrFilter = $rule | Get-NetFirewallAddressFilter -ErrorAction SilentlyContinue
        if ($addrFilter) {
            Write-Host "      RemoteAddress: $($addrFilter.RemoteAddress)" -ForegroundColor Gray
            Write-Host "      LocalAddress: $($addrFilter.LocalAddress)" -ForegroundColor Gray
        }
        Write-Host ""
    }
} else {
    Write-Host "    ✗ No Zotero firewall rules found!" -ForegroundColor Red
}

# 7. Check for blocking rules on port 5555
Write-Host "[7] Checking for BLOCKING rules on port 5555..." -ForegroundColor Yellow
$blockingRules = Get-NetFirewallRule -Enabled True -Action Block | Get-NetFirewallPortFilter | Where-Object { $_.LocalPort -eq 5555 }
if ($blockingRules) {
    Write-Host "    ⚠ Found blocking rules:" -ForegroundColor Red
    foreach ($filter in $blockingRules) {
        $rule = Get-NetFirewallRule -AssociatedNetFirewallPortFilter $filter
        Write-Host "      $($rule.DisplayName) - $($rule.Action)" -ForegroundColor Red
    }
} else {
    Write-Host "    ✓ No blocking rules found for port 5555" -ForegroundColor Green
}
Write-Host ""

# 8. Check VirtualBox configuration
Write-Host "[8] VirtualBox VM network configuration..." -ForegroundColor Yellow
$vboxManage = "P:\VirtualBox\VBoxManage.exe"
if (Test-Path $vboxManage) {
    $runningVMs = & $vboxManage list runningvms
    Write-Host "    Running VMs: $runningVMs" -ForegroundColor Gray

    if ($runningVMs -match '"Ubuntu 24.04"') {
        Write-Host "    Checking Ubuntu 24.04 network settings..." -ForegroundColor Gray
        $nicInfo = & $vboxManage showvminfo "Ubuntu 24.04" | Select-String "NIC 1"
        Write-Host "    $nicInfo" -ForegroundColor Gray
    }
} else {
    Write-Host "    ✗ VBoxManage not found at expected path" -ForegroundColor Red
}
Write-Host ""

# 9. Check Python firewall rules
Write-Host "[9] Checking Python executable firewall rules..." -ForegroundColor Yellow
if ($serverProcess) {
    $pythonPath = $process.Path
    $pythonRules = Get-NetFirewallRule | Where-Object {
        $appFilter = $_ | Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue
        $appFilter.Program -eq $pythonPath
    }
    if ($pythonRules) {
        Write-Host "    Found $($pythonRules.Count) rule(s) for Python:" -ForegroundColor Gray
        foreach ($rule in $pythonRules) {
            Write-Host "      $($rule.DisplayName): $($rule.Action) $($rule.Direction) (Enabled: $($rule.Enabled))" -ForegroundColor Gray
        }
    } else {
        Write-Host "    ⚠ No specific firewall rules for $pythonPath" -ForegroundColor Yellow
    }
}
Write-Host ""

# 10. Summary and recommendations
Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "RECOMMENDATIONS" -ForegroundColor Cyan
Write-Host "=" * 80 -ForegroundColor Cyan

if (-not $serverProcess) {
    Write-Host "❌ Server is not running. Start it first using start_bridge.bat" -ForegroundColor Red
}

if ($profiles | Where-Object { $_.Enabled -eq $true }) {
    Write-Host "⚠ Windows Firewall is enabled. If connection fails, you may need to:" -ForegroundColor Yellow
    Write-Host "   1. Add more permissive firewall rules" -ForegroundColor Yellow
    Write-Host "   2. Temporarily disable firewall for testing" -ForegroundColor Yellow
}

if (-not $zoteroRules -or $zoteroRules.Count -eq 0) {
    Write-Host "❌ No Zotero Bridge firewall rules found. Run:" -ForegroundColor Red
    Write-Host '   netsh advfirewall firewall add rule name="Zotero Bridge" dir=in action=allow protocol=tcp localport=5555 profile=any' -ForegroundColor Cyan
}

Write-Host ""
Write-Host "To test from Ubuntu VM, run:" -ForegroundColor White
Write-Host "   curl http://10.0.2.2:5555/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "=" * 80 -ForegroundColor Cyan
