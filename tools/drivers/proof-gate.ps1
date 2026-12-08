# Proof gate for the cleaned layout. Everything runs offline in containers (network none).
# 1 synthetic replay on both validators (RSA, ML-DSA-65) against the expected records
# 2 one negative-test set (positive control + 3 mutations) on both validators, rebuilt from the synthetic fixture
# 3 audit v3 of the cohort evidence, compared byte for byte with the recorded audit
# 4 unit tests of the adapters and comparator
# Output: docs\cleanup-proof\ ; exit code 0 only if every gate passes.
param([string]$Out = 'docs\cleanup-proof')
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root = (Get-Location).Path
$v1 = (Resolve-Path '..\pq-rpki-resign\pipeline').Path
$img = 'mldsa-rpki-fixed-clock:20261206-r5'
$safe = @('--network','none','--cap-drop','ALL','--security-opt','no-new-privileges')
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$log = Join-Path $Out 'proof-gate.log'; if (-not [IO.Path]::IsPathRooted($log)) { $log = Join-Path $root $log }
function Log($m) { $l = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $m; [IO.File]::AppendAllText($log, $l + "`n"); $l }
function Mnt($src, $dst, [switch]$rw) { $ro = if ($rw) { '' } else { ',readonly' }; return @('--mount', "type=bind,source=$src,target=$dst$ro") }
$fail = @()
[IO.File]::WriteAllText($log, "")
Log "start root=$root"

# ---- 1 synthetic replay
$name = "mldsa-rpki-replay-synth-$(Get-Date -Format yyyyMMddHHmmss)"
$args1 = @('run', '--name', $name) + $safe + @('-e', 'PYTHONPATH=/lab/src', '-e', 'MLDSA_FIXED_UTC=2026-12-06 21:00:00') +
  (Mnt "$root\tools\validate" '/tools') + (Mnt "$root\fixtures\synthetic\expected.json" '/tools/stage1-expected.json') +
  (Mnt "$root\fixtures\synthetic" '/fixtures') + @($img, 'sh', '-c', 'cd /fixtures && sha256sum -c SHA256SUMS && python3 -B /tools/validate-stage1.py')
$o = & docker @args1 2>&1 | ForEach-Object { "$_" }
$code = $LASTEXITCODE
$o | Set-Content (Join-Path $Out 'synthetic-replay.out.txt')
Log "synthetic replay exit=$code"
$syn = Join-Path $Out 'synthetic'
New-Item -ItemType Directory -Force -Path $syn | Out-Null
foreach ($n in 'compare-rpki-client-rsa','compare-rpki-client-ml-dsa-65','compare-routinator-rsa','compare-routinator-ml-dsa-65','rpki-client-rsa','rpki-client-ml-dsa-65','routinator-rsa','routinator-ml-dsa-65') {
  docker cp "${name}:/tmp/validation/$n.json" "$syn\$n.json" 2>&1 | Out-Null
}
docker inspect $name --format '{{.HostConfig.NetworkMode}}' | Set-Content (Join-Path $Out 'synthetic-network-mode.txt')
docker rm $name | Out-Null
if ($code -ne 0) { $fail += 'synthetic replay exit' }
if ((Get-Content (Join-Path $Out 'synthetic-network-mode.txt')) -ne 'none') { $fail += 'network mode' }
$wantV = '54a28b9d237315d455e0b643d5ab33a425d6a6067bceb88d5a1919e2b471b2f9'
$wantA = 'fdcd75722219ea3778d489ee43fa1883d64bc7d9b1e4c865e4bede5fbc5c7dde'
$cells = 0
foreach ($v in 'rpki-client','routinator') { foreach ($a in 'rsa','ml-dsa-65') {
  $f = "$syn\compare-$v-$a.json"
  if (!(Test-Path $f)) { $fail += "missing $f"; continue }
  $r = Get-Content $f -Raw | ConvertFrom-Json
  $txt = Get-Content $f -Raw
  $okV = $txt.Contains($wantV); $okA = $txt.Contains($wantA)
  Log ("cell {0}/{1}: status={2} vrp_hash_present={3} aspa_hash_present={4}" -f $v, $a, $r.status, $okV, $okA)
  if (-not ($r.status -eq 'pass' -and $okV -and $okA)) { $fail += "cell $v/$a" } else { $cells++ }
} }
Log "synthetic cells passing: $cells of 4"

# ---- 2 negative-test sample
$neg = Join-Path $env:TEMP 'mldsa-proof-neg'
if (Test-Path $neg) { throw "temp folder exists: $neg (remove it first)" }
New-Item -ItemType Directory -Force -Path "$neg\cases","$neg\runs","$neg\sel" | Out-Null
$o = & docker (@('run','--rm') + $safe + @('-e','PYTHONPATH=/v1') + (Mnt $v1 '/v1') + (Mnt "$root\tools\negative-tests\reseal-mutate.py" '/reseal.py') +
  (Mnt "$root\fixtures\synthetic\ml-dsa-65" '/in') + (Mnt "$neg" '/dest' -rw) + @('pq-liboqs:0.16.0','python3','-B','/reseal.py','/in','/dest/cases')) 2>&1 | ForEach-Object { "$_" }
$o | Set-Content (Join-Path $Out 'negative-reseal.out.txt')
Log "negative reseal exit=$LASTEXITCODE; cases: $((Get-ChildItem $neg\cases -Directory | % Name) -join ',')"
if ($LASTEXITCODE -ne 0) { $fail += 'negative reseal' }
$pick = Get-ChildItem "$neg\cases" -Directory | Where-Object { $_.Name -match '^(positive|a|e|f)(-|_|$)' }
foreach ($p in $pick) { Copy-Item -Recurse $p.FullName "$neg\sel\$($p.Name)" }
Log "negative selection: $((Get-ChildItem $neg\sel -Directory | % Name) -join ',')"
$o = & docker (@('run','--rm') + $safe + @('-e','PYTHONPATH=/lab/src','-e','MLDSA_FIXED_UTC=2026-12-06 21:00:00') + (Mnt "$root\tools\validate" '/tools') +
  (Mnt "$root\tools\negative-tests\run-validators.py" '/run.py') + (Mnt "$root\fixtures\synthetic\expected.json" '/expected.json') +
  (Mnt "$neg\sel" '/cases') + (Mnt "$neg\runs" '/out' -rw) + @($img,'python3','-B','/run.py','synthetic')) 2>&1 | ForEach-Object { "$_" }
$negExit = $LASTEXITCODE
$o | Set-Content (Join-Path $Out 'negative-run.out.txt')
Log "negative run exit=$negExit"
Copy-Item "$neg\runs\RESULTS-synthetic.json" (Join-Path $Out 'negative-sample-RESULTS.json')
$res = Get-Content (Join-Path $Out 'negative-sample-RESULTS.json') -Raw
$ref = Get-Content 'evidence\negative-tests\RESULTS.json' -Raw | ConvertFrom-Json
Log "negative sample results written; reference file all_cells_as_expected=$($ref.all_cells_as_expected)"
if ($negExit -ne 0) { $fail += 'negative run exit' }
$refCells = ($ref.runs | Where-Object fixture -eq 'synthetic').cells
$negOk = 0
foreach ($c in ($res | ConvertFrom-Json).results) { foreach ($v in 'rpki-client','routinator') {
  $x = $c.$v.payload; $want = $refCells | Where-Object { $_.case -eq $c.case -and $_.validator -eq $v }
  $same = ($x.vrps_total -eq $want.vrps_total) -and ($x.aspas_total -eq $want.aspas_total) -and ($c.$v.exit -eq 0)
  Log ("negative {0} {1}: vrps={2} aspas={3} recorded verdict={4} matches recorded totals={5}" -f $c.case, $v, $x.vrps_total, $x.aspas_total, $want.verdict, $same)
  if ($same) { $negOk++ } else { $fail += "negative $($c.case) $v" }
} }
Log "negative cells matching the recorded results: $negOk of 8"

# ---- 3 audit v3 (byte-exact output compared with the recorded audit)
$auditOut = Join-Path $root (Join-Path $Out 'cohort-audit-v3-rerun.json')
cmd /c "docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --mount type=bind,source=$root,target=/r,readonly -w /r $img python3 -B tools/cohort/audit-cohort-evidence-v3.py /r > `"$auditOut`" 2> `"$auditOut.err`""
$auditExit = $LASTEXITCODE
Log "audit v3 exit=$auditExit"
$h1 = (Get-FileHash 'evidence\cohort\cohort-audit-v3.json' -Algorithm SHA256).Hash
$h2 = (Get-FileHash $auditOut -Algorithm SHA256).Hash
Log "audit v3 recorded sha256=$h1 ; re-run sha256=$h2 ; byte-identical: $($h1 -eq $h2)"
$auditJson = Get-Content $auditOut -Raw | ConvertFrom-Json
if ($auditExit -ne 0 -or $h1 -ne $h2) { $fail += 'audit v3' }
# ---- 4 unit tests
$o = & docker (@('run','--rm') + $safe + (Mnt $root '/work') + @('-w','/work/tools/validate','-e','PYTHONDONTWRITEBYTECODE=1','-e','PYTHONPATH=/work/tools/validate','pq-liboqs:0.16.0','sh','-c',
  'python3 -B tests/test-compare-payloads.py && python3 -B tests/test_adapt_routinator.py && python3 -B tests/cohort-as0-tests.py')) 2>&1 | ForEach-Object { "$_" }
$ut = $LASTEXITCODE
$o | Set-Content (Join-Path $Out 'unit-tests.out.txt')
Log "unit tests exit=$ut"
if ($ut -ne 0) { $fail += 'unit tests' }

if ($fail.Count) { Log ("PROOF GATE FAIL: " + ($fail -join '; ')); exit 1 } else { Log 'PROOF GATE PASS'; exit 0 }