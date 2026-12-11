# Unified local verification gate for Crux v2
# Run before opening or updating any PR: .\scripts\verify_all.ps1
$ErrorActionPreference = "Stop"

Write-Host "[1/7] Ruff static lint..." -ForegroundColor Cyan
uv run ruff check src tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/7] Pyright static type check..." -ForegroundColor Cyan
uv run pyright src/crux
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[3/7] Security + Unit + Static/CLI Invariants (with coverage)..." -ForegroundColor Cyan
uv run pytest tests/security/ tests/unit/ --cov=crux --cov-report=term-missing:skip-covered -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[4/7] Headless Playwright E2E UI Suite (1440 / 1280 / 390)..." -ForegroundColor Cyan
uv run pytest tests/e2e/ -m e2e -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[5/7] Impeccable UI slop audit..." -ForegroundColor Cyan
$imp = npx --yes impeccable detect --json src/crux/dashboard/static/index.html
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($imp.Trim() -ne "[]") {
    Write-Error "Impeccable reported UI issues: $imp"
    exit 1
}

Write-Host "[6/7] Vault Gate D2 Audit (all committed protocols)..." -ForegroundColor Cyan
uv run crux verify-vault
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[7/7] ALL VERIFICATION GATES PASSED!" -ForegroundColor Green
