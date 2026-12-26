$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$dest = Join-Path $env:RUNNER_TEMP 'PrintPenguin install'
$env:PRINTPENGUIN_TEST_LOG = Join-Path $env:RUNNER_TEMP 'printpenguin-selftest.log'
function Invoke-CheckedProgram($file, $arguments) {
    $proc = Start-Process -FilePath $file -ArgumentList $arguments -WorkingDirectory $env:RUNNER_TEMP -Wait -PassThru
    if ($proc.ExitCode -ne 0) {
        if (Test-Path $env:PRINTPENGUIN_TEST_LOG) { Get-Content $env:PRINTPENGUIN_TEST_LOG }
        throw "$file failed with exit code $($proc.ExitCode)"
    }
}

$base = "$root\dist\printpenguin-$env:VERSION-windows-x64"
$shortcut = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\PrintPenguin.lnk"
Invoke-CheckedProgram "$base-setup.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /DIR=`"$dest`""
if (!(Test-Path $shortcut)) { throw "Missing Start menu shortcut" }
# An update removes libraries that are no longer part of the app.
$stale = "$dest\_internal\stale.dll"
Set-Content $stale 'old version'
# Before 0.7.0 the app was called PrinterPenguin. An update removes the old program and shortcut.
$renamed = "$dest\PrinterPenguin.exe", "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\PrinterPenguin.lnk"
$renamed | ForEach-Object { Set-Content $_ 'old name' }
Invoke-CheckedProgram "$base-setup.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /DIR=`"$dest`""
if (Test-Path $stale) { throw "Update left an old library behind" }
$renamed | ForEach-Object { if (Test-Path $_) { throw "Update left $_ behind" } }
Invoke-CheckedProgram "$dest\PrintPenguin.exe" '--selftest'
Invoke-CheckedProgram "$dest\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
if ((Test-Path "$dest\PrintPenguin.exe") -or (Test-Path $shortcut)) { throw "Uninstall failed" }

$portable = Join-Path $env:RUNNER_TEMP 'PrintPenguin portable'
Expand-Archive "$base.zip" -DestinationPath $portable
Invoke-CheckedProgram "$portable\PrintPenguin\PrintPenguin.exe" '--selftest'
