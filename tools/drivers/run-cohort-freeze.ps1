$ErrorActionPreference='Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root=(Get-Location).Path
$snapshot=(Resolve-Path '..\snapshot-backup-2026-12-04').Path
$v1=(Resolve-Path '..\pq-rpki-resign\pipeline').Path
foreach ($p in (Get-ChildItem -LiteralPath 'evidence\cohort\points' -Directory | Sort-Object Name)) {
  $dest=$p.FullName
  $name=$p.Name
  docker run --name "mldsa-rpki-cohort-freeze-$name-v1" --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/v1 --mount "type=bind,source=$v1,target=/v1,readonly" --mount "type=bind,source=$root\tools\cohort\pilot-freeze-input.py,target=/freeze.py,readonly" --mount "type=bind,source=$snapshot\ripe-apnic-original.tar.gz,target=/corpus,readonly" --mount "type=bind,source=$dest,target=/dest" pq-liboqs:0.16.0 python3 -B /freeze.py /corpus /dest/closure.json /dest/source 2>"$dest/freeze.err" | Set-Content -Encoding UTF8 "$dest/freeze.json"
  $ec=$LASTEXITCODE
  "freeze_exit=$ec" | Set-Content "$dest/freeze.status"
}
'done' | Set-Content 'evidence\cohort\cohort-freeze-status.txt'
