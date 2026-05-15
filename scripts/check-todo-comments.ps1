$ErrorActionPreference = "Stop"

$roots = @("backend/app", "web/src", "mobile/lib", "infra")
$extensions = @(".py", ".ts", ".tsx", ".js", ".jsx", ".dart", ".sql")
$requiredPattern = "TODO\([A-Z][A-Z0-9]+-\d+,\s*owner:\s*[^)]+\):"
$violations = @()

foreach ($root in $roots) {
    if (-not (Test-Path $root)) {
        continue
    }

    Get-ChildItem -Path $root -Recurse -File |
        Where-Object { $extensions -contains $_.Extension } |
        ForEach-Object {
            $file = $_.FullName
            Select-String -Path $file -Pattern "TODO" -SimpleMatch -CaseSensitive | ForEach-Object {
                if ($_.Line -notmatch $requiredPattern) {
                    $relativePath = Resolve-Path -Path $file -Relative
                    $violations += "${relativePath}:$($_.LineNumber): $($_.Line.Trim())"
                }
            }
        }
}

if ($violations.Count -gt 0) {
    Write-Host "Non-compliant TODO comments found:" -ForegroundColor Red
    $violations | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    Write-Host ""
    Write-Host "Use: TODO(VMS-123, owner: team): Action-oriented summary." -ForegroundColor Yellow
    exit 1
}

Write-Host "TODO comments are compliant." -ForegroundColor Green
