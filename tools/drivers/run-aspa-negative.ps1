# ASPA negative tests: re-seal the synthetic fixture and cohort case 02 with fresh ML-DSA-65 keys, apply one ASPA
# mutation per case (g-k, plus a positive control), validate on both validators offline, then run the AWS-LC verifier.
# Writes evidence\negative-tests\<fixture>-aspa\ and evidence\stage4-aspa\ and a done-file.
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$r = (Get-Location).Path
$v1 = (Resolve-Path '..\pq-rpki-resign\pipeline').Path
$safe = @('--network', 'none', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges')
$cases = @('positive', 'g-aspa-signature-byte', 'h-aspa-econtent-byte', 'i-aspa-oid-ml-dsa-44', 'j-aspa-duplicate-provider', 'k-aspa-customer-in-providers')
$fx = @{ synthetic = @("$r\fixtures\synthetic\ml-dsa-65", "$r\fixtures\synthetic\expected.json", '2026-12-06 21:00:00');
         cohort02 = @("$r\evidence\cohort\points\point-02\pq", "$r\evidence\cohort\points\point-02\source\pilot-expected.json", '2026-12-04 12:00:00') }
foreach ($f in 'synthetic', 'cohort02') {
  $dest = "$r\evidence\negative-tests\$f-aspa"
  if (Test-Path $dest) { throw "exists: $dest" }
  New-Item -ItemType Directory -Force "$dest\runs" | Out-Null
  $in, $expected, $clock = $fx[$f]
  & docker (@('run', '--rm') + $safe + @('-e', 'PYTHONPATH=/v1', '--mount', "type=bind,source=$v1,target=/v1,readonly",
    '--mount', "type=bind,source=$r\tools\negative-tests\reseal-mutate.py,target=/reseal.py,readonly",
    '--mount', "type=bind,source=$in,target=/in,readonly", '--mount', "type=bind,source=$dest,target=/dest",
    'pq-liboqs:0.16.0', 'python3', '-B', '/reseal.py', '/in', '/dest/cases') + $cases) > "$dest\build.log" 2>&1
  "reseal exit=$LASTEXITCODE" | Add-Content "$dest\build.log"
  & docker (@('run', '--rm') + $safe + @('-e', 'PYTHONPATH=/lab/src', '-e', "MLDSA_FIXED_UTC=$clock",
    '--mount', "type=bind,source=$r\tools\validate,target=/tools,readonly",
    '--mount', "type=bind,source=$r\tools\negative-tests\run-validators.py,target=/run.py,readonly",
    '--mount', "type=bind,source=$expected,target=/expected.json,readonly",
    '--mount', "type=bind,source=$dest\cases,target=/cases,readonly", '--mount', "type=bind,source=$dest\runs,target=/out",
    'mldsa-rpki-fixed-clock:20261206-r5', 'python3', '-B', '/run.py', "$f-aspa")) > "$dest\validate.log" 2>&1
  "validate exit=$LASTEXITCODE" | Add-Content "$dest\validate.log"
}
$out = "$r\evidence\stage4-aspa"
New-Item -ItemType Directory -Force $out | Out-Null
& docker (@('run', '--rm') + $safe + @('-e', 'PYTHONDONTWRITEBYTECODE=1', '--mount', "type=bind,source=$r,target=/r,readonly",
  '--mount', "type=bind,source=$out,target=/o", 'mldsa-rpki-stage4-awslc:1', 'sh', '/r/tools/stage4/run-stage4-aspa.sh')) > "$out\run.log" 2>&1
"exit=$LASTEXITCODE $(Get-Date -Format o)" | Set-Content "$out\done.txt"
