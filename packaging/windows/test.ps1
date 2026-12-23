$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$dest = Join-Path $env:RUNNER_TEMP 'PrinterPenguin install'
$env:PRINTERPENGUIN_TEST_LOG = Join-Path $env:RUNNER_TEMP 'printerpenguin-selftest.log'
function Invoke-CheckedProgram($file, $arguments) {
    $proc = Start-Process -FilePath $file -ArgumentList $arguments -WorkingDirectory $env:RUNNER_TEMP -Wait -PassThru
    if ($proc.ExitCode -ne 0) {
        if (Test-Path $env:PRINTERPENGUIN_TEST_LOG) { Get-Content $env:PRINTERPENGUIN_TEST_LOG }
        throw "$file failed with exit code $($proc.ExitCode)"
    }
}

$base = "$root\dist\printerpenguin-$env:VERSION-windows-x64"
$shortcut = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\PrinterPenguin.lnk"
Invoke-CheckedProgram "$base-setup.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /DIR=`"$dest`""
if (!(Test-Path $shortcut)) { throw "Missing Start menu shortcut" }
# An update removes libraries that are no longer part of the app.
$stale = "$dest\_internal\stale.dll"
Set-Content $stale 'old version'
Invoke-CheckedProgram "$base-setup.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /DIR=`"$dest`""
if (Test-Path $stale) { throw "Update left an old library behind" }
Invoke-CheckedProgram "$dest\PrinterPenguin.exe" '--selftest'
Invoke-CheckedProgram "$dest\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
if ((Test-Path "$dest\PrinterPenguin.exe") -or (Test-Path $shortcut)) { throw "Uninstall failed" }

$portable = Join-Path $env:RUNNER_TEMP 'PrinterPenguin portable'
Expand-Archive "$base.zip" -DestinationPath $portable
Invoke-CheckedProgram "$portable\PrinterPenguin\PrinterPenguin.exe" '--selftest'
