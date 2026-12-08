# Regenerates CHECKSUMS.sha256: SHA-256 of every tracked file except CHECKSUMS.sha256, STATUS.md (the running log) and gitlinks (embedded clone records).
# Format: "<sha256>  <path>" with LF line endings, so `sha256sum -c CHECKSUMS.sha256` works from the repository root.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $root
$links = @(git ls-files -s | Where-Object { $_ -match '^160000 ' } | ForEach-Object { ($_ -split "`t", 2)[1] })
$files = git -c core.quotepath=off ls-files | Where-Object { $links -notcontains $_ } | Where-Object { $_ -ne 'CHECKSUMS.sha256' -and $_ -ne 'STATUS.md' } | Sort-Object { $_ } -Culture ''
$sb = New-Object System.Text.StringBuilder
$sha = [Security.Cryptography.SHA256]::Create()
foreach ($f in $files) {
    $p = '\\?\' + (Join-Path $root ($f -replace '/', '\'))
    $fs = [IO.File]::OpenRead($p)
    try { $h = -join ($sha.ComputeHash($fs) | ForEach-Object { $_.ToString('x2') }) } finally { $fs.Dispose() }
    [void]$sb.Append("$h  $f`n")
}
[IO.File]::WriteAllText((Join-Path $root 'CHECKSUMS.sha256'), $sb.ToString(), (New-Object Text.UTF8Encoding $false))
"CHECKSUMS.sha256: $($files.Count) files"