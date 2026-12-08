$ErrorActionPreference='Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root=(Get-Location).Path
$v1=(Resolve-Path '..\pq-rpki-resign\pipeline').Path
$srcdir="$root\evidence\cohort\points\point-01"
$dest="$root\evidence\ripe-fix"
New-Item -ItemType Directory -Force $dest | Out-Null
"start $(Get-Date -Format o)" | Set-Content "$dest\run.log"
$common=@('--network','none','--cap-drop','ALL','--security-opt','no-new-privileges')
docker run --rm --name mldsa-rpki-ripe01-v2-rsa-build @common -e PYTHONPATH=/v1 --mount "type=bind,source=$v1,target=/v1,readonly" --mount "type=bind,source=$root\tools\sign\pilot-reissue-rsa-v2.py,target=/sign.py,readonly" --mount "type=bind,source=$srcdir\source,target=/src,readonly" --mount "type=bind,source=$srcdir\closure.json,target=/closure.json,readonly" --mount "type=bind,source=$dest,target=/dest" pq-liboqs:0.16.0 python3 -B /sign.py /src /closure.json /dest/rsa 2>"$dest\rsa-build.err" | Set-Content -Encoding UTF8 "$dest\rsa-build.json"
if ($LASTEXITCODE) { 'not_measured=rsa_signer_error' | Set-Content "$dest\rsa.status"; "EXIT rsa-build $(Get-Date -Format o)" | Set-Content "$dest\run.done"; exit }
function Check($slug,$fx,$tag) {
  $name="mldsa-rpki-ripe01-v2-check-$tag"
  docker rm -f $name 2>$null | Out-Null
  docker run --name $name @common -e PYTHONPATH=/lab/src -e "MLDSA_ALGORITHMS=$slug" -e 'MLDSA_FIXED_UTC=2026-12-04 12:00:00' --mount "type=bind,source=$root\tools\validate,target=/tools,readonly" --mount "type=bind,source=$srcdir\source\pilot-expected.json,target=/tools/stage1-expected.json,readonly" --mount "type=bind,source=$fx,target=/fixtures/$slug,readonly" mldsa-rpki-fixed-clock:20261206-r5 python3 -B /tools/validate-pilot.py 2>"$dest\$tag-check.err" | Set-Content -Encoding UTF8 "$dest\$tag-check.log"
  $ec=$LASTEXITCODE
  foreach($n in "compare-rpki-client-$slug.json","compare-routinator-$slug.json","rpki-client-$slug.json","routinator-$slug.json","rpki-client-$slug/out/json","$slug-experimental/vrps.json","rpki-client-$slug/stderr.log","$slug-experimental/routinator.log") {
    docker cp "${name}:/tmp/validation/$n" "$dest\$tag-$(($n -replace '/','_'))" 2>>"$dest\$tag-copy.err"
  }
  docker inspect --format '{{.Name}} network={{.HostConfig.NetworkMode}} exit={{.State.ExitCode}}' $name | Add-Content "$dest\containers.txt"
  docker rm $name | Out-Null
  return $ec
}
$ec=Check 'rsa' "$dest\rsa" 'rsa'
"rsa_exit=$ec" | Set-Content "$dest\rsa.status"
if ($ec -eq 0) {
  docker run --rm --name mldsa-rpki-ripe01-v2-pq-build @common -e PYTHONPATH=/v1 --mount "type=bind,source=$v1,target=/v1,readonly" --mount "type=bind,source=$root\tools\sign\pilot-reissue-mldsa-v2.py,target=/sign.py,readonly" --mount "type=bind,source=$srcdir\source,target=/src,readonly" --mount "type=bind,source=$srcdir\closure.json,target=/closure.json,readonly" --mount "type=bind,source=$dest,target=/dest" pq-liboqs:0.16.0 python3 -B /sign.py /src /closure.json /dest/pq 2>"$dest\pq-build.err" | Set-Content -Encoding UTF8 "$dest\pq-build.json"
  if ($LASTEXITCODE) { 'not_measured=pq_signer_error' | Set-Content "$dest\pq.status" } else {
    foreach($rep in 'a','b') { $e2=Check 'ml-dsa-65' "$dest\pq" "pq-$rep"; "pq_exit=$e2" | Add-Content "$dest\pq.status" }
  }
} else { 'not_measured=rsa_control_not_passed' | Set-Content "$dest\pq.status" }
"DONE $(Get-Date -Format o)" | Set-Content "$dest\run.done"