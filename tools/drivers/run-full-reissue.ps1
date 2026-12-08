# Re-sign the full frozen corpus (offline container). Writes evidence\full-corpus\local\<mode>\ and a done-file.
param([Parameter(Mandatory)][ValidateSet('rsa','mldsa65')][string]$Mode, [int]$Workers = 8)
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root = (Get-Location).Path
$snap = (Resolve-Path '..\snapshot-backup-2026-12-04').Path
$v1 = (Resolve-Path '..\pq-rpki-resign\pipeline').Path
$tal = (Resolve-Path '..\pq-rpki-resign\tal').Path
$out = Join-Path $root "evidence\full-corpus\local\$Mode"
if (Test-Path $out) { throw "output exists: $out" }
New-Item -ItemType Directory -Force $out | Out-Null
"started $(Get-Date -Format o)" | Set-Content "$out\status.txt"
$name = "mldsa-rpki-full-reissue-$Mode-$(Get-Date -Format yyyyMMddHHmmss)"
$name | Add-Content "$out\status.txt"
docker run --name $name --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/v1 -e PYTHONDONTWRITEBYTECODE=1 `
  --mount "type=bind,source=$v1,target=/v1,readonly" --mount "type=bind,source=$snap,target=/snap,readonly" `
  --mount "type=bind,source=$tal\ripe-ncc-ta.cer,target=/ta.cer,readonly" `
  --mount "type=bind,source=$root\tools\full-corpus,target=/t,readonly" --mount "type=bind,source=$out,target=/out" `
  pq-liboqs:0.16.0 python3 -B /t/reissue-full.py /snap/ripe-apnic-original.tar.gz /snap/dataset-manifest.sha256 /ta.cer /out $Mode $Workers 2> "$out\reissue.log"
$code = $LASTEXITCODE
docker inspect $name --format '{{.HostConfig.NetworkMode}} {{.State.ExitCode}} {{.State.StartedAt}} {{.State.FinishedAt}}' | Add-Content "$out\status.txt"
"exit=$code" | Add-Content "$out\status.txt"
"done $(Get-Date -Format o)" | Set-Content "$out\done.txt"