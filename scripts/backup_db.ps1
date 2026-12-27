# PrivacyLens PostgreSQL Backup Script (Windows PowerShell)
# Usage:
#   $env:BACKUP_DATABASE_URL = "postgresql://user:pass@host:5432/privacylens"
#   .\scripts\backup_db.ps1
# Never commit .sql or .dump backup files to Git!

param(
    [string]$OutDir = ".\backups"
)

$ErrorActionPreference = "Stop"

if (-not $env:BACKUP_DATABASE_URL) {
    Write-Error "Set BACKUP_DATABASE_URL in your environment before running this script."
    exit 1
}

if (-not (Get-Command pg_dump -ErrorAction SilentlyContinue)) {
    Write-Error "pg_dump not found. Install PostgreSQL client tools or run via Docker (postgres:16-alpine)."
    exit 1
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$outFile = Join-Path $OutDir "privacylens-$timestamp.dump"

Write-Output "Creating PostgreSQL backup at $outFile ..."
pg_dump --format=custom --no-owner --no-privileges --dbname="$env:BACKUP_DATABASE_URL" --file="$outFile"

Write-Output "Backup complete ($([Math]::Round((Get-Item $outFile).Length / 1KB, 1)) KB)."
Write-Output "Store this file securely offline or in private encrypted storage — never commit it to Git."
