<#
.SYNOPSIS
  Package FearlessOps minimal production release archive (deploy/fearlessops-release.tar.gz).
  Includes ONLY runtime essentials:
    - backend/app/
    - backend/data/processed/
    - backend/requirements-prod.txt
    - frontend/dist/
    - deploy/setup_server.sh
#>

$ErrorActionPreference = 'Stop'

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$DeployDir = Join-Path $RepoRoot 'deploy'
$StageDir = Join-Path $DeployDir '_stage_release'
$ArchivePath = Join-Path $DeployDir 'fearlessops-release.tar.gz'

# Verify required build artifacts exist
$DistIndex = Join-Path $RepoRoot 'frontend\dist\index.html'
if (-not (Test-Path $DistIndex)) {
  throw "frontend/dist/index.html not found. Run 'npm run build' in frontend/ first."
}

# Normalize setup_server.sh to LF line endings for Linux compatibility
$SetupScript = Join-Path $DeployDir 'setup_server.sh'
$SetupText = [System.IO.File]::ReadAllText($SetupScript, [System.Text.Encoding]::UTF8)
$SetupTextLF = $SetupText -replace "`r`n", "`n"
[System.IO.File]::WriteAllText($SetupScript, $SetupTextLF, (New-Object System.Text.UTF8Encoding($false)))

# Clean staging folder
if (Test-Path $StageDir) { Remove-Item -Recurse -Force $StageDir }
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

# Copy strictly required runtime files
$CopyMap = @(
  @{ Src = 'backend\app'; Dst = 'backend\app' },
  @{ Src = 'backend\data\processed'; Dst = 'backend\data\processed' },
  @{ Src = 'frontend\dist'; Dst = 'frontend\dist' }
)

foreach ($item in $CopyMap) {
  $srcPath = Join-Path $RepoRoot $item.Src
  $dstPath = Join-Path $StageDir $item.Dst
  New-Item -ItemType Directory -Force -Path (Split-Path $dstPath -Parent) | Out-Null
  Copy-Item -Path $srcPath -Destination $dstPath -Recurse -Force
}

Copy-Item -Path (Join-Path $RepoRoot 'backend\requirements-prod.txt') -Destination (Join-Path $StageDir 'backend\requirements-prod.txt') -Force
New-Item -ItemType Directory -Force -Path (Join-Path $StageDir 'deploy') | Out-Null
Copy-Item -Path $SetupScript -Destination (Join-Path $StageDir 'deploy\setup_server.sh') -Force

# Strip any __pycache__ or *.pyc from staged backend
Get-ChildItem -Path $StageDir -Directory -Recurse -Filter '__pycache__' | Remove-Item -Recurse -Force
Get-ChildItem -Path $StageDir -File -Recurse -Include '*.pyc','*.pyo' | Remove-Item -Force

# Create tar.gz archive using built-in Windows bsdtar
if (Test-Path $ArchivePath) { Remove-Item -Force $ArchivePath }
Push-Location $StageDir
try {
  tar -czf $ArchivePath backend frontend deploy
  if ($LASTEXITCODE -ne 0) { throw "tar exited with code $LASTEXITCODE" }
} finally {
  Pop-Location
}

# Cleanup staging dir
Remove-Item -Recurse -Force $StageDir

$SizeBytes = (Get-Item $ArchivePath).Length
$SizeMB = [Math]::Round($SizeBytes / 1MB, 3)
Write-Host "[package_release] Created $ArchivePath ($SizeMB MB / $SizeBytes bytes)"
Write-Host "[package_release] Top-level contents:"
tar -tzf $ArchivePath | Select-Object -First 25
