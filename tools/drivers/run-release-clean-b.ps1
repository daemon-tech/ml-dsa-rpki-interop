$ErrorActionPreference='Continue'
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$start=(Get-Date).ToUniversalTime().ToString('o')
"started=$start" | Set-Content evidence\stage0\release-replay-b\release-candidate-status-b.txt
$env:DOCKER_BUILDKIT='1'
docker build --platform linux/amd64 --progress plain --tag mldsa-rpki-repro:candidate-b _archive\release-clones\release-clean-b 2>&1 | ForEach-Object { "$_" } | Out-File -Encoding utf8 evidence\stage0\release-replay-b\release-candidate-build-b.log
$buildExit=$LASTEXITCODE
"build_exit=$buildExit" | Add-Content evidence\stage0\release-replay-b\release-candidate-status-b.txt
if ($buildExit -ne 0) { exit $buildExit }
docker run --name mldsa-rpki-release-replay-b --network none --cap-drop ALL --security-opt no-new-privileges mldsa-rpki-repro:candidate-b 2>&1 | ForEach-Object { "$_" } | Out-File -Encoding utf8 evidence\stage0\release-replay-b\release-candidate-run-b.log
$runExit=$LASTEXITCODE
"run_exit=$runExit" | Add-Content evidence\stage0\release-replay-b\release-candidate-status-b.txt
docker inspect mldsa-rpki-release-replay-b --format '{{.State.Status}} {{.State.ExitCode}} {{.HostConfig.NetworkMode}}' | Add-Content evidence\stage0\release-replay-b\release-candidate-status-b.txt
exit $runExit
