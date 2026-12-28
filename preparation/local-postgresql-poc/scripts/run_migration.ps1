
param(
    [Parameter(Mandatory = $true)]
    [Guid]$MigrationRunId,

    [Parameter(Mandatory = $true)]
    [string]$SourceDirectory
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "`n========================================"
Write-Host " Retail Data Platform Migration"
Write-Host "========================================"

Write-Host "Project root: $ProjectRoot"
Write-Host "Migration run: $MigrationRunId"
Write-Host "Source directory: $SourceDirectory"

if (-not (Test-Path -LiteralPath $SourceDirectory -PathType Container)) {
    throw "Source directory does not exist: $SourceDirectory"
}

$SourceDirectory = (Resolve-Path -LiteralPath $SourceDirectory).Path

Push-Location $ProjectRoot

try {
    $pythonCode = @"
from pathlib import Path
from uuid import UUID

from retail_migration.database import get_connection
from retail_migration.loading.migration_runner import run_migration

migration_run_id = UUID("$MigrationRunId")
source_directory = Path(r"$SourceDirectory")

with get_connection() as connection:
    result = run_migration(
        connection,
        migration_run_id,
        source_directory,
    )

print(f"\nMigration result: {result}")

if result != "COMPLETED":
    raise SystemExit(1)
"@

    uv run python -c $pythonCode

    if ($LASTEXITCODE -ne 0) {
        throw "Migration process failed with exit code $LASTEXITCODE."
    }

    Write-Host "`nMigration completed successfully." -ForegroundColor Green
}
finally {
    Pop-Location
}
