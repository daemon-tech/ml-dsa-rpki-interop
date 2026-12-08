# Validate one full-corpus tree with one validator (offline, fixed clock, tmpfs work area). Writes a done-file.
param([Parameter(Mandatory)][ValidateSet('rsa','mldsa65')][string]$Mode,
      [Parameter(Mandatory)][ValidateSet('rpki-client','routinator')][string]$Validator,
      [string]$Run = 'a', [string]$Clock = '2026-12-04 03:00:00')
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root = (Get-Location).Path
$tree = Join-Path $root "evidence\full-corpus\local\$Mode"
if (!(Test-Path "$tree\tree.tar")) { throw "missing $tree\tree.tar" }
$out = Join-Path $tree "validate-$Validator-$Run"
if (Test-Path $out) { throw "output exists: $out" }
New-Item -ItemType Directory -Force $out | Out-Null
$name = "mldsa-rpki-full-validate-$Mode-$Validator-$Run"
"started $(Get-Date -Format o) $name" | Set-Content "$out\status.txt"
docker run --name $name --network none --cap-drop ALL --security-opt no-new-privileges -e "MLDSA_FIXED_UTC=$Clock" -e PYTHONDONTWRITEBYTECODE=1 `
  --tmpfs /work:rw,exec,size=12g,mode=1777 `
  --mount "type=bind,source=$root\tools\validate,target=/tools,readonly" --mount "type=bind,source=$root\tools\full-corpus,target=/t,readonly" `
  --mount "type=bind,source=$tree\tree.tar,target=/in/tree.tar,readonly" --mount "type=bind,source=$out,target=/out" `
  mldsa-rpki-fixed-clock:20261206-r5 python3 -B /t/validate-full.py $Validator /in/tree.tar /out > "$out\driver.out" 2> "$out\driver.err"
$code = $LASTEXITCODE
docker inspect $name --format '{{.HostConfig.NetworkMode}} {{.State.ExitCode}} {{.State.OOMKilled}} {{.State.StartedAt}} {{.State.FinishedAt}}' | Add-Content "$out\status.txt"
"exit=$code" | Add-Content "$out\status.txt"
"done $(Get-Date -Format o)" | Set-Content "$out\done.txt"