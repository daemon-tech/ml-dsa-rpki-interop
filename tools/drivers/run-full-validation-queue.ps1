# Run validation cells one after another (nothing else in parallel, so wall time and memory are comparable).
param([string[]]$Cells = @('rsa:rpki-client:a','rsa:routinator:a','mldsa65:rpki-client:b','mldsa65:routinator:b','rsa:rpki-client:b','rsa:routinator:b'))
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$q = 'evidence\full-corpus\local\validation-queue.txt'
"queue started $(Get-Date -Format o)" | Set-Content $q
foreach ($c in $Cells) {
  $m, $v, $r = $c -split ':'
  "start $c $(Get-Date -Format o)" | Add-Content $q
  & (Join-Path $PSScriptRoot 'run-full-validate.ps1') -Mode $m -Validator $v -Run $r
  "end $c $(Get-Date -Format o) $(Get-Content "evidence\full-corpus\local\$m\validate-$v-$r\status.txt" -Tail 1)" | Add-Content $q
  docker rm "mldsa-rpki-full-validate-$m-$v-$r" | Out-Null
}
"queue done $(Get-Date -Format o)" | Add-Content $q
"done" | Set-Content 'evidence\full-corpus\local\validation-queue.done'