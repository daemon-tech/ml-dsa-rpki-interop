param([string]$Container = 'mldsa-rpki-stage0-20261206-r5')
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$state = docker inspect --format '{{json .State}}' $Container
if ($LASTEXITCODE -ne 0) { throw 'Stage 0 container is not available' }
$run = $state | ConvertFrom-Json
$state
if ($run.Running) { docker logs --tail 8 $Container; exit 0 }
$out = Join-Path $PWD ('evidence\stage0\collected-' + ($Container -replace '^mldsa-rpki-stage0-\d+-',''))
if (-not (Test-Path -LiteralPath $out)) { New-Item -ItemType Directory -Path $out | Out-Null }
$state | Set-Content -Encoding utf8 -LiteralPath (Join-Path $out 'container-state.json')
$ErrorActionPreference = 'Continue'
docker logs --timestamps $Container 2>&1 | Set-Content -Encoding utf8 -LiteralPath (Join-Path $out 'run.log')
docker cp "${Container}:/lab/new-evidence/." $out
$rp = Join-Path $out 'this-run-rp-validation-matrix.json'
$rt = Join-Path $out 'this-run-routinator-matrix.json'
if ((Test-Path -LiteralPath $rp) -and (Test-Path -LiteralPath $rt)) {
    & (Join-Path $PSScriptRoot 'check-stage0.ps1') -RpkiClient $rp -Routinator $rt |
      Tee-Object -FilePath (Join-Path $out 'fixture-verification.json')
} else {
    Get-Content -LiteralPath (Join-Path $out 'run.log') -Tail 25
}

