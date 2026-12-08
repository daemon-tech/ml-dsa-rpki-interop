param(
  [Parameter(Mandatory=$true)][string]$RpkiClient,
  [Parameter(Mandatory=$true)][string]$Routinator
)
$ErrorActionPreference = 'Stop'
$rp = Get-Content -LiteralPath $RpkiClient -Raw | ConvertFrom-Json
$rt = Get-Content -LiteralPath $Routinator -Raw | ConvertFrom-Json
$expected = @('AS64496|192.0.2.0/24|24','AS64496|2001:db8::/32|48') | Sort-Object
$cells = [ordered]@{
  'rpki-client RSA experimental' = $rp.cases.rsa_baseline.patched_experimental
  'rpki-client ML-DSA-65 experimental' = $rp.cases.pure_mldsa65.patched_experimental
  'Routinator RSA experimental' = $rt.cases.rsa_baseline.experimental
  'Routinator ML-DSA-65 experimental' = $rt.cases.pure_mldsa65.experimental
  'rpki-client RSA unmodified' = $rp.cases.rsa_baseline.unmodified
}
$report = foreach ($entry in $cells.GetEnumerator()) {
  $cell = $entry.Value
  $actual = @($cell.vrps | Where-Object { $null -ne $_ } | ForEach-Object {
      '{0}|{1}|{2}' -f $_.asn, $_.prefix, $_.max_length
    } | Sort-Object)
  [pscustomobject]@{
    cell = $entry.Key
    pass = ($null -ne $cell -and $null -ne $cell.returncode -and
      $cell.returncode -eq 0 -and $cell.vrp_count -eq $expected.Count -and
      ($actual -join ';') -ceq ($expected -join ';'))
    exit_code = $cell.returncode
    records = $actual
  }
}
$passed = @($report | Where-Object { -not $_.pass }).Count -eq 0
[pscustomobject]@{
  all_expected_vrp_records_match = $passed
  aspa = 'Not evaluated by upstream VRP matrices'
  rpki_client_matrix_sha256 = (Get-FileHash -LiteralPath $RpkiClient).Hash
  routinator_matrix_sha256 = (Get-FileHash -LiteralPath $Routinator).Hash
  cells = $report
} | ConvertTo-Json -Depth 6
if (-not $passed) { exit 1 }

