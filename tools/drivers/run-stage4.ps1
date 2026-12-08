# Stage 4 driver: independent ML-DSA-65 verification with AWS-LC (no OpenSSL, no liboqs). Writes evidence\stage4\ and a done-file.
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root = (Get-Location).Path
$out = Join-Path $root 'evidence\stage4'
New-Item -ItemType Directory -Force $out | Out-Null
$tree = Join-Path $root 'evidence\full-corpus\local\mldsa65'
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONDONTWRITEBYTECODE=1 `
  --mount "type=bind,source=$root,target=/r,readonly" --mount "type=bind,source=$tree,target=/tree,readonly" `
  --mount "type=bind,source=$out,target=/o" mldsa-rpki-stage4-awslc:1 sh /r/tools/stage4/run-stage4.sh > "$out\run.log" 2>&1
"exit=$LASTEXITCODE $(Get-Date -Format o)" | Set-Content "$out\done.txt"