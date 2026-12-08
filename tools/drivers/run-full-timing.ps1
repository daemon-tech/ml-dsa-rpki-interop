# Timing series: 10 clean runs per cell (rsa/mldsa65 x rpki-client/routinator), one container at a time.
# Cell order rotates each round so slow drift of the host does not favour one cell. Per run it records the
# CPU seconds used by host processes outside Docker/WSL during the run (background load).
param([int]$Rounds = 10)
Set-Location -LiteralPath (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
$cells = @('rsa:rpki-client','mldsa65:rpki-client','rsa:routinator','mldsa65:routinator')
$q = 'evidence\full-corpus\local\timing-queue.txt'
$bg = 'evidence\full-corpus\local\timing-background.csv'
"queue started $(Get-Date -Format o)" | Set-Content $q
"run,cell,start,end,background_cpu_seconds,top_background_process" | Set-Content $bg
function Snap { $h=@{}; Get-Process | Where-Object { $_.Name -notmatch '^(vmmem|vmmemWSL|com\.docker|docker|Docker Desktop|wsl|wslhost|wslservice|Idle|System)' } | ForEach-Object { if ($_.CPU) { $h["$($_.Id)|$($_.Name)"] = $_.CPU } }; $h }
for ($r = 1; $r -le $Rounds; $r++) {
  $run = 't{0:D2}' -f $r
  for ($i = 0; $i -lt $cells.Count; $i++) {
    $c = $cells[($i + $r - 1) % $cells.Count]; $m, $v = $c -split ':'
    $busy = docker ps -q; if ($busy) { "WARN containers running before $c $run" | Add-Content $q }
    $a = Snap; $t0 = Get-Date -Format o
    "start $c $run $t0" | Add-Content $q
    & (Join-Path $PSScriptRoot 'run-full-validate.ps1') -Mode $m -Validator $v -Run $run
    $b = Snap; $t1 = Get-Date -Format o
    $d = @{}; foreach ($k in $b.Keys) { $d[$k] = $b[$k] - ($(if ($a.ContainsKey($k)) { $a[$k] } else { 0 })) }
    $sum = [math]::Round((($d.Values | Measure-Object -Sum).Sum), 1); $top = ($d.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1)
    "$run,$c,$t0,$t1,$sum,$($top.Key.Split('|')[1]):$([math]::Round($top.Value,1))" | Add-Content $bg
    "end $c $run $t1 $(Get-Content "evidence\full-corpus\local\$m\validate-$v-$run\status.txt" -Tail 1)" | Add-Content $q
    docker rm "mldsa-rpki-full-validate-$m-$v-$run" | Out-Null
  }
}
"queue done $(Get-Date -Format o)" | Add-Content $q
"done" | Set-Content 'evidence\full-corpus\local\timing-queue.done'