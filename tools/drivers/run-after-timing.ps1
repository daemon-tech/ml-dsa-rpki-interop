# Usage: run-after-timing.ps1 [ARCHIVE_DIR]; ARCHIVE_DIR holds the frozen snapshot archive (default: snapshot-backup-2026-12-04 next to the repository).
param([string]$archiveDir = (Join-Path (Split-Path (Resolve-Path (Join-Path $PSScriptRoot '..\..')) -Parent) 'snapshot-backup-2026-12-04'))
# After the timing series: summarize timings, run the ASPA negative tests, then the full-corpus reconstruction
# from a fresh clone. Strictly sequential, so no Docker job overlaps the timing series. Progress: evidence\review-fixes-queue.txt
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$r = (Get-Location).Path
$q = "$r\evidence\review-fixes-queue.txt"
function log($m) { "$(Get-Date -Format o) $m" | Add-Content $q }
log 'waiting for evidence\full-corpus\local\timing-queue.done'
while (-not (Test-Path "$r\evidence\full-corpus\local\timing-queue.done")) { Start-Sleep 60 }
log 'timing done; summarizing'
New-Item -ItemType Directory -Force "$r\evidence\full-corpus\timing" | Out-Null
& docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONDONTWRITEBYTECODE=1 `
  --mount "type=bind,source=$r,target=/r,readonly" --mount "type=bind,source=$r\evidence\full-corpus\timing,target=/o" `
  pq-liboqs:0.16.0 python3 -B /r/tools/full-corpus/summarize-timing.py /r/evidence/full-corpus/local /o > "$r\evidence\full-corpus\timing\summarize.log" 2>&1
log "summarize exit=$LASTEXITCODE"
log 'ASPA negative tests'
& powershell -NoProfile -ExecutionPolicy Bypass -File "$r\tools\drivers\run-aspa-negative.ps1" > "$r\evidence\aspa-negative-driver.log" 2>&1
log "ASPA negative exit=$LASTEXITCODE"
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$clone = Join-Path (Split-Path $r -Parent) "_recon-clone-$stamp"
& git clone -q $r $clone 2>&1 | Add-Content $q
log "fresh clone $clone at $(git -C $clone log -1 --format=%h)"
$bash = 'C:\Program Files\Git\bin\bash.exe'
& $bash -c "cd '$($clone.Replace('\','/'))' && sh replay-kit/full-corpus.sh $archiveDir" > "$clone\full-corpus-run.log" 2>&1
log "full-corpus exit=$LASTEXITCODE log=$clone\full-corpus-run.log"
'done' | Set-Content "$r\evidence\review-fixes-queue.done"
