[CmdletBinding()]
param(
    [switch]$SkipTests,
    [switch]$SkipInstaller,
    [switch]$UseCurrentPython
)
$ErrorActionPreference = "Stop"
$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $SourceDir
$VenvDir = Join-Path $SourceDir ".venv-build"
$ArtifactsDir = Join-Path $RepoRoot "artifacts"
$BundleDir = Join-Path $ArtifactsDir "AirKeys"
if ($env:OS -ne "Windows_NT") { throw "AirKeys packaging must run on Windows." }
if ($UseCurrentPython) {
    # CI already installs and caches dependencies; avoid a second venv and pip install.
    $Python = (Get-Command "python" -ErrorAction Stop).Source
} else {
    $Python = Join-Path $VenvDir "Scripts\python.exe"
}
Push-Location $SourceDir
try {
    if (-not $UseCurrentPython) {
        if (-not (Test-Path $Python)) {
            py -3 -m venv $VenvDir
            if ($LASTEXITCODE -ne 0) { throw "Could not create build virtual environment." }
        }
        & $Python -m pip install --upgrade pip
        if ($LASTEXITCODE -ne 0) { throw "Could not upgrade pip." }
        & $Python -m pip install -r requirements.txt -r requirements-build.txt
        if ($LASTEXITCODE -ne 0) { throw "Could not install build dependencies." }
    }
    if (-not $SkipTests) {
        & $Python -m unittest discover -s tests -v
        if ($LASTEXITCODE -ne 0) { throw "Unit tests failed; refusing to package." }
    }
    & $Python -m PyInstaller --noconfirm --clean --onedir --console --name AirKeys --collect-all pynput --collect-submodules winrt --add-data "src;src" cli.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
    $BuiltExe = Join-Path $SourceDir "dist\AirKeys\AirKeys.exe"
    & $BuiltExe --help
    if ($LASTEXITCODE -ne 0) { throw "Packaged executable smoke test failed." }

    # Build a separate windowed desktop control centre. The same executable
    # can relaunch itself with __service__ to host the BLE service process.
    & $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name AirKeys-ControlCenter --collect-all pynput --collect-submodules winrt --add-data "src;src" gui.py
    if ($LASTEXITCODE -ne 0) { throw "Control Center packaging failed." }
    $BuiltGui = Join-Path $SourceDir "dist\AirKeys-ControlCenter\AirKeys-ControlCenter.exe"
    if (-not (Test-Path $BuiltGui)) { throw "Control Center executable was not produced." }
    if (Test-Path $BundleDir) { Remove-Item $BundleDir -Recurse -Force }
    New-Item -ItemType Directory -Path $BundleDir -Force | Out-Null
    Copy-Item (Join-Path $SourceDir "dist\AirKeys\*") $BundleDir -Recurse -Force
    $ControlCenterDir = Join-Path $BundleDir "ControlCenter"
    New-Item -ItemType Directory -Path $ControlCenterDir -Force | Out-Null
    Copy-Item (Join-Path $SourceDir "dist\AirKeys-ControlCenter\*") $ControlCenterDir -Recurse -Force
    $LauncherDir = Join-Path $RepoRoot "Standalone Application"
    Get-ChildItem $LauncherDir -Filter "*.bat" | Copy-Item -Destination $BundleDir -Force
    Copy-Item (Join-Path $RepoRoot "README.md") (Join-Path $BundleDir "README-AirKeys.md") -Force
    $ZipPath = Join-Path $ArtifactsDir "AirKeys-portable-windows-x64.zip"
    if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
    Compress-Archive -Path (Join-Path $BundleDir "*") -DestinationPath $ZipPath -CompressionLevel Optimal
    if (-not $SkipInstaller) {
        $Iscc = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
        if (-not $Iscc) { throw "Inno Setup compiler (ISCC.exe) was not found. Install Inno Setup or pass -SkipInstaller." }
        # Keep locally built installer metadata aligned with the source version.
        $VersionLine = Select-String -Path (Join-Path $SourceDir "src\__init__.py") -Pattern '^__version__\s*=\s*"([^"]+)"'
        if (-not $VersionLine -or -not $VersionLine.Matches[0].Success) {
            throw "Could not read __version__ from src\__init__.py."
        }
        $AppVersion = $VersionLine.Matches[0].Groups[1].Value
        & $Iscc.Source "/DMyAppVersion=$AppVersion" (Join-Path $RepoRoot "Installer\AirKeys.iss")
        if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }
    }
    Write-Host "Build completed. Output: $ArtifactsDir" -ForegroundColor Green
}
finally { Pop-Location }
