param()
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) { throw 'Windows .NET Framework 4 compiler is required.' }
$output = Join-Path $projectRoot 'FruitMap.exe'
& $compiler /nologo /target:winexe /optimize+ /platform:anycpu /reference:System.Windows.Forms.dll /reference:System.Drawing.dll ("/out:" + $output) (Join-Path $PSScriptRoot 'FruitMapLauncher.cs')
if ($LASTEXITCODE -ne 0) { throw 'Launcher build failed.' }
Get-Item -LiteralPath $output | Select-Object FullName, Length
