# Zotero Bridge Firewall Fix Script
# Run as Administrator

Write-Host "Zotero Bridge Firewall Fix" -ForegroundColor Cyan
Write-Host "=" * 60

# Check how many firewall rules exist (this might explain the freeze)
Write-Host "`nCounting total firewall rules..."
$allRules = Get-NetFirewallRule
Write-Host "Total rules: $($allRules.Count)" -ForegroundColor Yellow

# Remove old rules
Write-Host "`nRemoving old Zotero Bridge rules..."
Get-NetFirewallRule -DisplayName "*Zotero*" | Remove-NetFirewallRule -ErrorAction SilentlyContinue
Write-Host "Old rules removed" -ForegroundColor Green

# Add new comprehensive rule with explicit scope
Write-Host "`nAdding new firewall rule with LocalSubnet scope..."
New-NetFirewallRule -DisplayName "Zotero Bridge - Port 5555" `
    -Direction Inbound `
    -Protocol TCP `
    -LocalPort 5555 `
    -Action Allow `
    -Profile Any `
    -RemoteAddress LocalSubnet,10.0.0.0/8,192.168.0.0/16,172.16.0.0/12 `
    -Enabled True

Write-Host "✓ Firewall rule created" -ForegroundColor Green

# Verify the rule
Write-Host "`nVerifying new rule..."
$newRule = Get-NetFirewallRule -DisplayName "Zotero Bridge - Port 5555"
if ($newRule) {
    Write-Host "✓ Rule exists and is enabled: $($newRule.Enabled)" -ForegroundColor Green
    $addrFilter = $newRule | Get-NetFirewallAddressFilter
    Write-Host "  RemoteAddress: $($addrFilter.RemoteAddress)" -ForegroundColor Gray
} else {
    Write-Host "✗ Rule creation failed!" -ForegroundColor Red
}

Write-Host "`n" + "=" * 60
Write-Host "Now test from Ubuntu VM:" -ForegroundColor White
Write-Host "  curl http://10.0.2.2:5555/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "If it still fails, run test_connection.ps1 for advanced diagnostics" -ForegroundColor Yellow
