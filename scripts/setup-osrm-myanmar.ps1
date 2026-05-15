param(
    [string[]]$MapUrl = @(
        "https://download.geofabrik.de/asia/myanmar-latest.osm.pbf",
        "https://download3.bbbike.org/osm/pbf/region/asia/myanmar.osm.pbf"
    ),
    [switch]$ForceDownload,
    [long]$MinMapBytes = 50000000
)

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$osrmDir = Join-Path $repoRoot "infra\osrm"
$pbfPath = Join-Path $osrmDir "region.osm.pbf"
$tmpPbfPath = Join-Path $osrmDir "region.osm.pbf.download"
$osrmPath = Join-Path $osrmDir "region.osrm"

function Invoke-CheckedCommand {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$FilePath $($Arguments -join ' ') failed with exit code $LASTEXITCODE"
    }
}

function Test-UsableMapFile {
    param([string]$Path)

    if (-not (Test-Path $Path)) {
        return $false
    }

    $file = Get-Item $Path
    return $file.Length -ge $MinMapBytes
}

function Save-MapFile {
    param(
        [string[]]$Urls,
        [string]$Destination,
        [string]$TemporaryPath
    )

    $lastError = $null
    foreach ($url in $Urls) {
        Write-Host "Downloading OSM extract from $url"
        Remove-Item -Force $TemporaryPath -ErrorAction SilentlyContinue
        try {
            Invoke-WebRequest -Uri $url -OutFile $TemporaryPath
            if (-not (Test-UsableMapFile $TemporaryPath)) {
                $downloaded = Get-Item $TemporaryPath -ErrorAction SilentlyContinue
                $size = if ($downloaded) { $downloaded.Length } else { 0 }
                throw "Downloaded file appears incomplete ($size bytes)."
            }

            Move-Item -Force $TemporaryPath $Destination
            return
        } catch {
            $lastError = $_
            Write-Warning "Download failed from $url. $($_.Exception.Message)"
        }
    }

    Remove-Item -Force $TemporaryPath -ErrorAction SilentlyContinue
    throw "Unable to download a complete map file from any configured source. Last error: $lastError"
}

New-Item -ItemType Directory -Force -Path $osrmDir | Out-Null
Set-Location $repoRoot

if ($ForceDownload -or -not (Test-UsableMapFile $pbfPath)) {
    if (Test-Path $pbfPath) {
        $existing = Get-Item $pbfPath
        Write-Host "Existing map file is missing, forced, or too small ($($existing.Length) bytes). Re-downloading..."
    } else {
        Write-Host "Downloading Myanmar OSM extract..."
    }

    Save-MapFile -Urls $MapUrl -Destination $pbfPath -TemporaryPath $tmpPbfPath
} else {
    Write-Host "Using existing $pbfPath"
}

Write-Host "Cleaning previous OSRM artifacts..."
Remove-Item -Force (Join-Path $osrmDir "region.osrm*") -ErrorAction SilentlyContinue

Write-Host "Preparing OSRM routing graph. This can take several minutes..."
Invoke-CheckedCommand docker compose --profile optional run --rm osrm-prep

if (-not (Test-Path $osrmPath)) {
    throw "OSRM preparation finished without creating region.osrm. Check the docker logs above."
}

Write-Host "Starting OSRM service..."
Invoke-CheckedCommand docker compose --profile optional up -d --force-recreate osrm

Write-Host "Testing OSRM route endpoint..."
$testUrl = "http://localhost:5000/route/v1/driving/96.1951,16.8661;96.1470,16.9980?overview=false"
$response = Invoke-RestMethod -Uri $testUrl

if ($response.code -ne "Ok") {
    throw "OSRM responded, but route test did not return Ok. Response code: $($response.code)"
}

Write-Host "OSRM is ready at http://localhost:5000"
