$ErrorActionPreference='Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root=(Get-Location).Path
$snapshot=(Resolve-Path '..\snapshot-backup-2026-12-04').Path
$v1=(Resolve-Path '..\pq-rpki-resign\pipeline').Path
docker run --name mldsa-rpki-cohort-closure-v2b --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/v1 --entrypoint python3 --mount "type=bind,source=$v1,target=/v1,readonly" --mount "type=bind,source=$root,target=/work,readonly" --mount "type=bind,source=$snapshot,target=/snapshot,readonly" pq-liboqs:0.16.0 /work/tools/cohort/cohort-check-closure.py /snapshot/ripe-apnic-original.tar.gz /work/evidence/cohort/cohort-selection-v2-local.json /snapshot/dataset-manifest.sha256 2>evidence\cohort\cohort-closure-v2b-local.err | Set-Content -LiteralPath evidence\cohort\cohort-closure-v2b-local.json -Encoding UTF8
$code=$LASTEXITCODE
"closure_exit=$code" | Set-Content evidence\cohort\cohort-closure-v2b-status.txt
exit $code

