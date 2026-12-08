$ErrorActionPreference='Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$root=(Get-Location).Path
$v1=(Resolve-Path '..\pq-rpki-resign\pipeline').Path
$study=[DateTimeOffset]::Parse('2026-12-04T12:00:00Z')
$deadline=(Get-Date).AddMinutes(15)
foreach($p in (Get-ChildItem -LiteralPath 'evidence\cohort\points' -Directory | Where-Object Name -in 'point-07','point-08' | Sort-Object Name)) {
 $dest=$p.FullName
 $name=$p.Name
 while (!(Test-Path "$dest/freeze.status") -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 2 }
 if (!(Test-Path "$dest/freeze.status")) {'not_measured=freeze_timeout' | Set-Content "$dest/pq-as0.status";continue}
 if ((Get-Content "$dest/freeze.status") -ne 'freeze_exit=0') {'not_measured=source_freeze_error' | Set-Content "$dest/pq-as0.status";continue}
 $f=Get-Content "$dest/freeze.json" -Raw | ConvertFrom-Json
 if (!$f.nonempty_time_intersection -or $study -lt [DateTimeOffset]::Parse($f.time_intersection_start.ToString()) -or $study -ge [DateTimeOffset]::Parse($f.time_intersection_end.ToString())) {'not_measured=clock_outside_source_interval' | Set-Content "$dest/pq-as0.status";continue}
 while (!(Test-Path "$dest/rsa.status") -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 2 }
 if (!(Test-Path "$dest/rsa.status")) {'not_measured=rsa_timeout' | Set-Content "$dest/pq-as0.status";continue}
 $rsav2=Get-Content "$dest/rsa-as0-recheck/status.json" -Raw | ConvertFrom-Json
 if ($null -eq $rsav2 -or $rsav2.'rpki-client' -ne 0 -or $rsav2.routinator -ne 0) {throw "Missing or failed corrected RSA measurement"}
 $sign="mldsa-rpki-cohort-pq-build-$name-v2"
 docker run --name $sign --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/v1 --mount "type=bind,source=$v1,target=/v1,readonly" --mount "type=bind,source=$root\tools\sign\pilot-reissue-mldsa.py,target=/sign.py,readonly" --mount "type=bind,source=$dest,target=/dest" pq-liboqs:0.16.0 python3 -B /sign.py /dest/source /dest/closure.json /dest/pq 2>"$dest/pq-build.err" | Set-Content -Encoding UTF8 "$dest/pq-build.json"
 if ($LASTEXITCODE) {'not_measured=pq_signer_error' | Set-Content "$dest/pq-as0.status";continue}
 foreach($rep in "a","b") {
 $test="mldsa-rpki-cohort-pq-check-$name-v2-$rep"
 docker run --name $test --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/lab/src -e MLDSA_ALGORITHMS=ml-dsa-65 -e 'MLDSA_FIXED_UTC=2026-12-04 12:00:00' --mount "type=bind,source=$root\tools\validate,target=/tools,readonly" --mount "type=bind,source=$dest\source\pilot-expected.json,target=/tools/stage1-expected.json,readonly" --mount "type=bind,source=$dest\pq,target=/fixtures/ml-dsa-65,readonly" mldsa-rpki-fixed-clock:20261206-r5 python3 -B /tools/validate-pilot.py 2>"$dest/pq-check-$rep.err" | Set-Content -Encoding UTF8 "$dest/pq-check-$rep.log"
 $ec=$LASTEXITCODE
 foreach($n in 'compare-rpki-client-ml-dsa-65.json','compare-routinator-ml-dsa-65.json','rpki-client-ml-dsa-65.json','routinator-ml-dsa-65.json','rpki-client-ml-dsa-65/out/json','ml-dsa-65-experimental/vrps.json','rpki-client-ml-dsa-65/stderr.log') {
  docker cp "${test}:/tmp/validation/$n" "$dest/pq-$rep-$(($n -replace '/','_'))" 2>>"$dest/pq-copy-$rep.err"
 }
 "pq_exit=$ec" | Add-Content "$dest/pq-as0.status"
 }
}
'done' | Set-Content 'evidence\cohort\cohort-pq-as0-status.txt'


