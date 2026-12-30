
# ============================================================
# Script: 02_network_security_assessment.ps1
# Purpose: Assess Windows Firewall configuration relevant
#          to the local PostgreSQL source database.
# ============================================================

$EvidenceDirectory = Join-Path $PSScriptRoot "..\..\evidence\security"

New-Item -ItemType Directory -Path $EvidenceDirectory -Force |
    Out-Null

# SEC-EV-006: Windows Firewall profiles
Get-NetFirewallProfile |
    Select-Object Name, Enabled, DefaultInboundAction, DefaultOutboundAction |
    Export-Csv -Path (Join-Path $EvidenceDirectory "SEC-EV-006_firewall_profiles.csv") `
        -NoTypeInformation

# SEC-EV-007: Rules matching PostgreSQL port 5432
Get-NetFirewallPortFilter |
    Where-Object { $_.LocalPort -eq "5432" } |
    Get-NetFirewallRule |
    Select-Object DisplayName, Enabled, Direction, Action, Profile |
    Export-Csv -Path (Join-Path $EvidenceDirectory "SEC-EV-007_postgresql_firewall_rules.csv") `
        -NoTypeInformation

Write-Host "Firewall assessment completed."
Write-Host "Evidence saved to: $EvidenceDirectory"



# execute --> 
# cd "F:\WeCloudData\AI\EnterpriseRetailDataMigration\preparation\local-postgresql-poc\database\source\assessment\scripts\powershell"
#.\02_network_security_assessment.ps1